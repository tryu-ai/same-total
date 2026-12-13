-- The public synthetic account convention is OPS-<PROCESSOR>-<CURRENCY>.
-- No account inference from row numbers. No hidden reports are reconstructed.
CREATE TEMP TABLE candidates AS
SELECT p.payout_id AS aid,s.stmt_line_id AS bid,
       coalesce(length(p.payout_ref)>0 AND contains(s.reference,p.payout_ref),false) AS has_ref
FROM read_payouts p JOIN read_bank s
ON s.bank_account=upper('OPS-'||p.processor||'-'||p.settle_currency)
AND p.settle_currency=s.currency AND p.expected_arrival_date=s.value_date AND p.amount_minor=s.amount_minor
AND CASE WHEN p.amount_minor<0 THEN 'debit' ELSE 'credit' END=s.direction;

CREATE TEMP TABLE anchors AS
SELECT aid,bid FROM candidates WHERE has_ref
QUALIFY count(*) OVER(PARTITION BY aid)=1 AND count(*) OVER(PARTITION BY bid)=1;

-- Never use the residual date/amount heuristic on unresolved conflicting full references.
CREATE TEMP TABLE remaining AS
SELECT aid,bid FROM candidates ANTI JOIN (SELECT aid FROM candidates WHERE has_ref) x USING(aid)
 ANTI JOIN (SELECT bid FROM candidates WHERE has_ref) y USING(bid)
QUALIFY count(*) OVER(PARTITION BY aid)=1 AND count(*) OVER(PARTITION BY bid)=1;

CREATE TEMP TABLE edges AS
WITH all_edges AS (
 SELECT aid,bid,
  CASE WHEN count(*) OVER(PARTITION BY aid)=1 AND count(*) OVER(PARTITION BY bid)=1 THEN 3 ELSE 1 END AS mask
 FROM candidates
 UNION ALL
 SELECT aid,bid,12 FROM anchors
 UNION ALL
 SELECT aid,bid,8 FROM remaining
)
SELECT aid,bid,bit_or(mask)::UTINYINT AS mask FROM all_edges GROUP BY aid,bid;
