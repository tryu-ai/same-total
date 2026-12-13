-- Each shard contains one or more complete processor/entity scopes. No labels are in this file.
CREATE TEMP TABLE a AS
SELECT txn_id AS aid, processor AS rail, entity_id AS unit,
       CASE type WHEN 'charge' THEN 'capture' WHEN 'dispute' THEN 'chargeback' ELSE type END AS kind,
       currency AS ccy, created_at::DATE AS day_a, amount_minor AS gross_a,
       NULLIF(processor_ref,'') AS ref_a, NULLIF(order_id,'') AS order_a
FROM read_ledger;

-- Can a supplied batch header be reconciled to its listed line items?
CREATE TEMP TABLE good AS
WITH posted AS (
  SELECT payout_id, count(*) AS n, sum(net_amount_minor) AS paid,
         min(processor) AS rail, min(entity_id) AS unit, min(settle_currency) AS ccy, min(sales_date) AS day_b
  FROM read_lines WHERE payout_id IS NOT NULL
  GROUP BY payout_id
  HAVING count(net_amount_minor)=count(*) AND min(processor)=max(processor)
    AND min(entity_id)=max(entity_id) AND min(settle_currency)=max(settle_currency)
    AND min(sales_date)=max(sales_date)
)
SELECT p.payout_id FROM read_payouts p JOIN posted z USING (payout_id)
WHERE z.n=p.line_count AND z.paid=p.amount_minor AND z.rail=p.processor
  AND z.unit=p.entity_id AND z.ccy=p.settle_currency AND z.day_b=p.sales_date
QUALIFY count(*) OVER (PARTITION BY p.payout_id)=1;

CREATE TEMP TABLE b AS
SELECT b.line_id AS bid,b.processor AS rail,b.entity_id AS unit,b.line_type AS kind,b.gross_currency AS ccy,
       b.sales_date AS day_b,b.gross_amount_minor AS gross_b,NULLIF(b.merchant_ref,'') AS order_b,
       b.processor_txn_ref AS ref_b, b.fee_amount_minor AS fee, b.net_amount_minor AS net,
       b.fx_rate AS fx,b.settle_currency AS paid_ccy,b.payout_id AS batch, good.payout_id IS NOT NULL AS checked,
       CASE WHEN b.line_type='capture' AND length(b.processor_txn_ref)>=10
            THEN coalesce(try_cast(regexp_extract(b.processor_txn_ref,'-([1-9][0-9]{0,2})$',1) AS INTEGER),0)
            ELSE 0 END AS part,
       CASE WHEN part>0 THEN regexp_replace(b.processor_txn_ref,'-[1-9][0-9]{0,2}$','')
            ELSE b.processor_txn_ref END AS base
FROM read_lines b LEFT JOIN good ON b.payout_id=good.payout_id
WHERE b.processor_txn_ref IS NOT NULL AND b.processor_txn_ref<>'' AND b.line_type IN ('capture','refund','chargeback');

-- A collision is eligible for rescue only if the business fields agree. The line ID
-- and batch reference are intentionally not used to define equal payloads.
CREATE TEMP TABLE repeated AS
WITH hits AS (
   SELECT rail,unit,ref_b FROM b GROUP BY ALL HAVING count(*)>1
)
SELECT rail,unit,ref_b,count(*) AS copies,
       count(batch)=1 AND count_if(checked)=1 AND
       count(DISTINCT (kind,ccy,gross_b,fee,net,fx,paid_ccy,day_b,order_b))=1 AS can_recover
FROM b JOIN hits USING(rail,unit,ref_b)
GROUP BY rail,unit,ref_b;

CREATE TEMP TABLE picked AS
SELECT b.rail,b.unit,b.kind,b.ccy,b.day_b,b.gross_b,b.order_b,b.bid,b.base,b.part,
       r.copies IS NOT NULL AS rescued
FROM b LEFT JOIN repeated r USING(rail,unit,ref_b)
WHERE r.copies IS NULL OR (r.can_recover AND b.checked);

-- Never infer how many captures a processor should have sent. Require the *observed*
-- parts to run from 1 to K without gaps or unresolved duplicate references.
CREATE TEMP TABLE conflict AS
SELECT DISTINCT rail,unit,base FROM b JOIN repeated USING(rail,unit,ref_b)
WHERE NOT can_recover;

CREATE TEMP TABLE bundles AS
SELECT rail,unit,base,min(kind) AS kind,min(ccy) AS ccy,min(day_b) AS day_b,
       max(order_b) AS order_b,sum(gross_b) AS gross_b,bool_or(rescued) AS rescued
FROM picked ANTI JOIN conflict USING(rail,unit,base)
GROUP BY rail,unit,base
HAVING ((count(*)=1 AND min(part)=0) OR
        (count(*)>=2 AND min(part)=1 AND max(part)=count(*) AND count(DISTINCT part)=count(*)))
   AND min(ccy)=max(ccy) AND min(kind)=max(kind) AND min(day_b)=max(day_b)
   AND count(gross_b) IN (0,count(*))
   AND (count(order_b)=0 OR min(order_b)=max(order_b));

-- Two separate equijoins prevent a Cartesian product when the primary reference is absent.
CREATE TEMP TABLE strong AS
WITH proposed AS (
    SELECT a.aid,g.rail,g.unit,g.base,g.rescued,'reference' AS basis
    FROM a JOIN bundles g USING (rail,unit,ccy,kind)
    WHERE a.ref_a=g.base AND (g.gross_b IS NULL OR a.gross_a=g.gross_b)
      AND (g.order_b IS NULL OR starts_with(a.order_a,g.order_b))
    UNION ALL
    SELECT a.aid,g.rail,g.unit,g.base,g.rescued,'order' AS basis
    FROM a JOIN bundles g USING (rail,unit,ccy,kind)
    WHERE a.ref_a IS NULL AND a.order_a=g.order_b AND (g.gross_b IS NULL OR a.gross_a=g.gross_b)
)
SELECT * FROM proposed
QUALIFY count(*) OVER (PARTITION BY aid)=1 AND count(*) OVER (PARTITION BY rail,unit,base)=1;

CREATE TEMP TABLE weak AS
WITH leftovers AS (
  SELECT a.* FROM a ANTI JOIN strong USING(aid) WHERE a.ref_a IS NULL
), candidates AS (
  SELECT g.* FROM bundles g ANTI JOIN strong USING(rail,unit,base)
  WHERE g.gross_b IS NOT NULL
), proposed AS (
  SELECT a.aid,g.rail,g.unit,g.base,g.rescued,'residual' AS basis
  FROM leftovers a JOIN candidates g USING(rail,unit,ccy,kind)
  WHERE a.gross_a=g.gross_b AND abs(a.day_a-g.day_b)<=1
    AND (g.order_b IS NULL OR (length(g.order_b)<length(a.order_a) AND starts_with(a.order_a,g.order_b)))
)
SELECT * FROM proposed
QUALIFY count(*) OVER (PARTITION BY aid)=1 AND count(*) OVER (PARTITION BY rail,unit,base)=1;

-- Bit mask per unique candidate: raw 1, unique raw 2, eager 4, hold 8, batch 16, residual 32.
CREATE TEMP TABLE edges AS
WITH exact AS (
  SELECT aid,bid,
   CASE WHEN count(*) OVER(PARTITION BY aid)=1 AND count(*) OVER(PARTITION BY bid)=1 THEN 3 ELSE 1 END AS mask
  FROM a JOIN b USING(rail,unit,ccy,kind) WHERE a.ref_a=b.ref_b
), eager AS (
  SELECT aid,bid,4 AS mask FROM a JOIN b USING(rail,unit,ccy,kind) WHERE a.ref_a=b.base
  UNION ALL
  SELECT aid,bid,4 AS mask FROM a JOIN b USING(rail,unit,ccy,kind) WHERE a.ref_a IS NULL AND a.order_a=b.order_b
), safer AS (
  SELECT m.aid,b.bid,CASE WHEN m.rescued THEN 48 ELSE 56 END AS mask
  FROM strong m JOIN picked b USING(rail,unit,base)
  UNION ALL
  SELECT m.aid,b.bid,32 AS mask FROM weak m JOIN picked b USING(rail,unit,base)
), combined AS (
  SELECT * FROM exact UNION ALL SELECT * FROM eager UNION ALL SELECT * FROM safer
)
SELECT aid,bid,bit_or(mask)::UTINYINT AS mask FROM combined GROUP BY aid,bid;
