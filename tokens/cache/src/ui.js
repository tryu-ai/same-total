(()=>{
  "use strict";
  const $=id=>document.getElementById(id);
  const T=(en,cn)=>ZH?cn:en;
  const put=(id,t)=>$(id).textContent=t;
  const fmt=n=>n.toLocaleString("en-US");
  const make=(tag,t="")=>{const x=document.createElement(tag);x.textContent=t;return x;};
  const amount=(x,rate=4,repeat=1)=>{
    // x = 20 * base-token equivalents. Use exact 10^-9 USD amounts, including half dollars/M.
    const raw=BigInt(Math.abs(x))*BigInt(rate*10)*BigInt(repeat);
    const nanos=raw*5n;
    const whole=nanos/1000000000n, frac=String(nanos%1000000000n).padStart(9,"0");
    const part=frac.slice(0,2)+frac.slice(2).replace(/0+$/,"");
    return (x<0?"−":"")+"$"+fmt(whole)+"."+part;
  };
  const span=(row,toText)=>row[0]===row[1]?toText(row[0]):row.map(toText).join(" – ");
  const pc=(x,y)=> (x===y?"":x>y?"+":"−")+Math.abs((x-y)/y*100).toFixed(2)+"%";
  function trial(s){
    const base=compareCache.combine(compareCache.read(EXAMPLES.twins));
    return compareCache.project({...base,off_reads:s},24576);
  }
  function slider(n){
    const ex=trial(n);
    const gap=ex.on_minus_off20[0],on=ex.on20[0],off=ex.off20[0];
    $("survive").value=n;
    put("count",fmt(n));
    put("onBill",amount(on,4,10000));
    put("offBill",amount(off,4,10000));
    const diff=amount(Math.abs(gap),4,10000);
    put("result",gap<0?T(`Writes on save ${diff}`,`开写入省 ${diff}`):T(`Writes on cost ${diff} more`,`开写入贵 ${diff}`));
    $("result").classList.toggle("high",gap>0);
    put("threshold",T(`With 24,576 writes you need at least 6,468 extra reads to save. Here the difference is ${fmt(8192-n)}.`,
       `写入 24,576 个，至少要多读 6,468 个才省钱。当前多读 ${fmt(8192-n)} 个。`));
    for(const b of document.querySelectorAll("[data-stay]"))b.setAttribute("aria-pressed",String(+b.dataset.stay===n));
  }
  for(const b of document.querySelectorAll("[data-stay]"))b.onclick=()=>slider(+b.dataset.stay);
  function example(n){
    slider(n);$("ruler").scrollIntoView();$("survive").focus({preventScroll:true});
  }
  $("survive").oninput=e=>slider(+e.target.value);
  $("cold").onclick=()=>example(0);
  $("warm").onclick=()=>example(8192);
  slider(0);
  const configs={
    main:T("5 min · 4,096","5 分钟 · 4,096"),
    short:T("1 min · 4,096","1 分钟 · 4,096"),
    long:T("15 min · 4,096","15 分钟 · 4,096"),
    high:T("5 min · 8,192","5 分钟 · 8,192"),
    tree5:T("Per tree · 5 s lag","树内 · 延迟 5 秒"),
    tree0:T("Per tree · 0 s lag","树内 · 延迟 0 秒"),
    tree30:T("Per tree · 30 s lag","树内 · 延迟 30 秒"),
    pool5:T("Artificial pool · 5 s","虚构合池 · 延迟 5 秒")
  };
  const names={
    agent:T("Agent sessions","智能体会话"),
    traceA:T("Interactive chat","交互聊天"),
    traceB:T("API automation","API 自动化"),
    coder:T("Code generation","代码生成"),
    thinking:T("Long reasoning","长推理")
  };
  let dataset="agent";
  function choose(k,setting){
    dataset=k;
    const items=k==="agent"?["main","short","long","high"]:["tree5","tree0","tree30","pool5"];
    $("assumption").replaceChildren(...items.map(id=>new Option(configs[id],id)));
    if(setting && items.includes(setting))$("assumption").value=setting;
    for(const b of document.querySelectorAll("[data-dataset]"))b.setAttribute("aria-pressed",String(b.dataset.dataset===k));
    replay();
  }
  function replay(){
    const key=$("assumption").value,row=STUDY[dataset][key],agent=dataset==="agent";
    put("traceTitle",(agent?"FreeInference · ":"Qwen-Bailian · ")+names[dataset]);
    put("size",T(`${fmt(row.requests)} requests · ${fmt(row.units)} scopes`,`${fmt(row.requests)} 条请求 · ${fmt(row.units)} 个统计组`));
    put("change",pc(row.wait,row.default));
    $("change").classList.toggle("high",row.wait>row.default);
    const saved=row.defaultW-row.waitW, missed=row.defaultR-row.waitR;
    const w=saved>=0?T(`${fmt(saved)} fewer writes`,`少写 ${fmt(saved)}`):T(`${fmt(-saved)} more writes`,`多写 ${fmt(-saved)}`);
    put("why",T(`${w} and ${fmt(missed)} fewer reads, counted in tokens.`,`${w} 个，少读 ${fmt(missed)} 个，均按 token 计。`));
    for(const key of ["cold","default","wait","last"]){
      $(key+"Bar").style.width=(100*row[key]/row.cold/1.25)+"%";
      put(key+"Val",(100*row[key]/row.cold).toFixed(2));
    }
    put("units",key==="pool5"?T("The entire trace shares one hypothetical cache. It provides only one combined outcome.","整份样本假设共用一个缓存，只能得到一个合计结果。"):
      T(`Waiting costs less in ${fmt(row.win)} groups, more in ${fmt(row.lose)}, and the same in ${fmt(row.tie)}.`,
        `等一次更省的有 ${fmt(row.win)} 组，更贵的有 ${fmt(row.lose)} 组，持平的有 ${fmt(row.tie)} 组。`));
    const note=agent?T("Each session is one group. All sharing is restricted to the same session, provider and model. No single-call sessions here.","每个会话一组。只允许同一会话、提供方、模型内共享。这里没有单次请求会话。"):
      key==="pool5"?T("The namespace is fictional. A counterexample to test scope assumptions only.","公共范围是刻意构造的，只用于检验共享假设。"):
      dataset==="traceB"?T("Every request in this sample is a root. A tree cannot reuse anything here by construction.","这份样本每条请求都是根节点。限定树内时，规则本身就排除了复用。"):
      T("One group per connected request tree. Five-minute lookback. The assumed delay substitutes for unknown completion times.","一个请求树一组，回看五分钟，用设定的延迟代替未知的完成时间。");
    put("note",note);
  }
  $("assumption").onchange=replay;
  for(const b of document.querySelectorAll("[data-dataset]"))b.onclick=()=>choose(b.dataset.dataset);
  $("flip").onclick=()=>{
    choose("coder",dataset==="coder"&&$("assumption").value==="tree5"?"pool5":"tree5");
    $("sets").scrollIntoView({block:"start"});
    $("assumption").focus({preventScroll:true});
  };
  choose("agent");
  const labels={unknown:T("Two columns only","只有两列"),warm:T("Already warm","已有缓存"),
    cold:T("Fresh cache","当前两次调用前为空"),other:T("Mixed lengths","混合长度"),
    more:T("Off reads more","关写入后读得更多"),entry:T("Manual totals","手工总计"),file:T("Local CSV","本机 CSV")};
  const states={on:T("Writes on cost less","开写入更省"),off:T("Writes off cost less","关写入更省"),
    on_or_equal:T("On costs no more","开写入不更贵"),off_or_equal:T("Off costs no more","关写入不更贵"),
    equal:T("Same estimated cost","试算相同"),depends:T("Either could cost less","仍可能向两边变化")};
  const messages={
    include:T("Choose the writes-on file first.","请先选择开启写入的文件。"),
    shape:T("Use two unsigned integers per row. No whitespace, thousands separators or blank lines.","每行两个非负整数，不含空格、空行、千位分隔符或前导零。"),
    header:T("Exact header required: input,cached","首行须为 input,cached。"),
    range:T("Check counts. Input 1 to 2,000,000. Reads cannot exceed input. Use only eligible Gemini 4 text calls for reads.","每次输入 1 到 2,000,000，读取不能超过输入。未满 4,096 却有读取时请先核实适用规则。"),
    size:T("Use 1 to 200,000 data rows per file, no more than 4 MB.","每份文件 1 至 20 万行，最多 4 MB。"),
    order:T("The files differ in row count or per-row input. Match tasks before comparing.","两份文件行数或对应输入量不同，请先对齐任务。"),
    total:T("Use whole tokens. Input from 1 to 400 billion. Reads plus the ceiling cannot exceed input.","按完整 token 填写，输入 1 到 4,000 亿，命中加上限不能超过输入。"),
    write:T("Writes exceed the ceiling or are not whole tokens.","写入量超过上限或不是非负整数。"),
    off:T("Check the off reads. They cannot exceed total input.","关闭后的读取量须为非负整数且不能超过总输入。"),
    io:T("Cannot read the selected UTF-8 file.","未能读取所选 UTF-8 文件。")
  };
  const ids=["total","hit","cap","write","off"];
  let report=null,raw=null,source="",stamp=0;
  function blank(alert=""){
    report=null;
    $("error").hidden=!alert;put("error",alert);
    $("estimate").hidden=true;
    $("download").disabled=$("print").disabled=true;
    for(const k of ["verdict","span","a","b","c","w","s","step","guard","reason","paper"])put(k,"");
  }
  function countText(id,missing){
    const x=$(id).value;
    if(x===""&&missing!==undefined)return missing;
    return /^(0|[1-9][0-9]{0,11})$/.test(x)?+x:NaN;
  }
  function sourceTag(){
    return (["file","entry"].includes(source)?"":T("Example · ","示例 · "))+labels[source]+
      (raw?T(` · ${fmt(raw.calls)} calls · ${fmt(raw.at_floor)} at 4,096+`,` · ${fmt(raw.calls)} 次 · 达到 4,096 的有 ${fmt(raw.at_floor)} 次`):"");
  }
  function update(){
    blank();
    put("sourceLabel",sourceTag());
    const i=countText("total"), r=countText("hit"), cap=countText("cap",i<4096?0:i-r), s=countText("off",null),w=countText("write",null);
    try{
      if((i<4096&&(r>0||cap>0||s>0))||(raw&&raw.at_floor===0&&s>0))throw new Error("range");
      const params={calls:raw?.calls??null,at_floor:raw?.at_floor??null,input:i,reads:r,write_cap:cap,off_reads:s};
      const out=compareCache.project(params,w);
      const rate=+$("price").value;
      const money=x=>amount(x,rate);
      const bound=w===null?[0,cap]:[w,w],known=s!==null;
      const safeWrites=out.max_writes_for_no_increase;
      report={...out,origin:source,usd_per_million:rate,model:$("price").selectedOptions[0].text.split("　")[0],
        basis:"Gemini Developer API, paid Standard input, Jan 12 2027 scenario. Divide cost20 by 20 for equivalent base tokens."};
      $("estimate").hidden=false;$("download").disabled=$("print").disabled=false;
      put("a",span(out.on20,money));put("b",span(out.off20,money));put("c",money(out.base20_same_reads));
      put("w",span(bound,fmt));put("s",span(known?[s,s]:[0,r],fmt));
      put("verdict",states[out.direction]);
      put("span",span(out.on_minus_off20,x=>(x>0?"+":"")+money(x)));
      let note;
      if(!known){
        note=T("We allow off reads from zero through all current reads. Fill them in to narrow the range.","暂设关闭后的读取量从零到当前全部命中。补上关闭后的读取量可缩小范围。");
      }else if(s>r){
        note=T("More reads with writes off. Check warmth, routing, sampling and task order before explaining the difference.","关闭后反而读得更多。先查两轮的初始缓存、路由、抽样与任务顺序。");
      }else{
        note=T(`At these read counts the write premium is covered up to ${fmt(safeWrites)} written tokens. Eligible ceiling here is ${fmt(cap)}.`,
          `按这两轮的读取量，最多写 ${fmt(safeWrites)} 个 token 能抵消加价。本批的可写上限是 ${fmt(cap)} 个。`);
      }
      put("reason",note);
      const need=w===null?Math.floor(5*cap/19)+1:out.extra_reads_for_strict_saving;
      put("step",T(`At ${fmt(w??cap)} writes, strict savings require at least ${fmt(need)} extra reads.`,
        `按写入 ${fmt(w??cap)} 个计，至少需要额外读取 ${fmt(need)} 个才会更省。`));
      if(i<4096 || raw?.at_floor===0){
        put("reason",T("No input reaches 4,096 tokens in this sample.","本批没有任何一次输入达到 4,096 个 token。"));
        put("step",T("The simulated write premium is zero.","在这套规则下，模拟写入加价为零。"));
      }
      put("guard",T("USD · input only · same traffic. Bounds may be loose. Confirm initial cache state and priced writes.","美元 · 只算同批输入。边界可能较宽，需复查初始缓存和实际计费写入量。"));
    }catch(e){blank(messages[e.message]||messages.total);}
  }

function selected(button){
    for(const b of document.querySelectorAll("[data-try]"))b.setAttribute("aria-pressed",String(button===b.dataset.try));
  }
  function clearFiles(){
    $("onFile").value="";$("offFile").value="";
  }
  function load(results,kind,writes){
    stamp++;raw=results;source=kind;selected(kind);clearFiles();
    put("fileState","");
    for(const [j,v] of [raw.input,raw.reads,raw.write_cap,writes,raw.off_reads].entries())$(ids[j]).value=v??"";
    update();
  }
  function tryIt(key){
    const v=compareCache.read(EXAMPLES[key==="other"?"mixed":"twins"]);
    const off=key==="cold"?compareCache.read(EXAMPLES["cold-off"]):key==="warm"?compareCache.read(EXAMPLES["warm-off"]):null;
    const t=compareCache.combine(v,off);
    if(key==="more")t.off_reads=12288;
    load(t,key,off?t.write_cap:null);
  }
  function clear(){
    stamp++;clearFiles();raw=null;source="entry";selected(null);
    for(const id of ids)$(id).value="";
    put("fileState","");put("sourceLabel",labels.entry);$("price").value="4";
    blank(T("Cleared. Enter two totals or try an example.","已清除。请填两个总数或选择示例。"));
  }
  for(const b of document.querySelectorAll("[data-try]"))b.onclick=()=>tryIt(b.dataset.try);
  $("reset").onclick=()=>clear();
  for(const id of ids)$(id).oninput=()=>{
    stamp++;clearFiles();put("fileState","");
    selected(null);
    if(["total","hit","cap"].includes(id)){
      raw=null;
      if(id!=="cap")$("cap").value="";
      $("write").value="";$("off").value="";
    }
    if(source!=="file"||!raw)source="entry";
    update();
  };
  $("price").onchange=()=>{if(report)update();};
  for(const id of ["onFile","offFile"])$(id).onchange=()=>{
    stamp++;raw=null;source="file";selected(null);put("sourceLabel",labels.file);
    for(const k of ids)$(k).value="";
    const n=Number(Boolean($("onFile").files[0]))+Number(Boolean($("offFile").files[0]));
    const note=T(`${n} file(s) selected. Click Read locally.`,`已选择 ${n} 份文件。点「本机读取」。`);
    put("fileState",note);blank(note);
  };
  async function readFile(f){
    if(f.size>4000000)throw new Error("size");
    return compareCache.read(new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer()));
  }
  $("load").onclick=async()=>{
    const now=++stamp;
    const a=$("onFile").files[0],b=$("offFile").files[0];
    raw=null;source="file";put("sourceLabel",labels.file);selected(null);
    for(const k of ids)$(k).value="";
    blank(T("Checking…","校验中…"));
    try{
      if(!a)throw new Error("include");
      const left=await readFile(a),right=b?await readFile(b):null;
      if(now!==stamp)return;
      const t=compareCache.combine(left,right);
      load(t,"file",null);
      put("fileState",T("Loaded totals. File inputs cleared.","汇总已读入。文件选择已清除。"));
      $("check").scrollIntoView();$("write").focus({preventScroll:true});
    }catch(e){
      if(now!==stamp)return;
      const msg=Object.hasOwn(messages,e.message)?messages[e.message]:messages.io;
      blank(msg);put("fileState",msg);
      clearFiles();
    }
  };
  function download(data,type,name){
    const url=URL.createObjectURL(new Blob([data],{type}));
    const n=make("a");
    n.href=url;n.download=name;document.body.append(n);n.click();n.remove();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  $("download").onclick=()=>{if(report)download(JSON.stringify(report,null,2)+"\n","application/json","cache-summary.json");};
  for(const n of document.querySelectorAll("[data-file]"))n.onclick=()=>{
    const id=n.dataset.file;
    download(EXAMPLES[id],"text/csv;charset=utf8",id+".csv");
  };
  function printSheet(){
    const page=$("paper");
    page.replaceChildren();
    if(!report)return;
    page.append(make("h2",T("Gemini 4 · Cache writes","Gemini 4 · 缓存写入")),
      make("p",T("Jan 12, 2027 scenario · Standard input · ","2027 年 1 月 12 日假设 · Standard 输入 · ")+report.model+"　$"+report.usd_per_million+" / 1M"),
      make("p",sourceTag()),make("p",T("Total input ","总输入 ")+fmt(report.input)+T(" · Reads "," · 开启读取 ")+fmt(report.reads)+T(" · Ceiling "," · 可写上限 ")+fmt(report.write_cap)),
      make("p",T("Writes on minus off, USD","开写入减关闭，美元")));
    const summary=$("estimate").cloneNode(true);
    summary.removeAttribute("id");
    for(const n of summary.querySelectorAll("[id]"))n.removeAttribute("id");
    page.append(summary,make("p",T("A missing write count ranges from zero to the eligible ceiling. With unknown off reads the scenario ranges from no reads to all current reads surviving. Validate actual billing and billing units separately.","未知写入量按零至可写上限，未知关闭后读取按零至现有命中保留。实际用量与费用需另行核验。")),
      make("p","tryu-ai.github.io/same-total/tokens/cache/　·　2026.12.14"));
  }
  addEventListener("beforeprint",printSheet);
  addEventListener("afterprint",()=>put("paper",""));
  $("print").onclick=()=>{if(report){printSheet();window.print();}};
  addEventListener("pagehide",clear);
  function hash(){
    const token=location.hash.slice(1);
    const links=["study","rules","ruler","check","twins","coder","chat","tree","pool","cold-case","warm-case"];
    if(["tree","pool","coder","chat"].includes(token)){
      choose(token==="chat"?"traceA":"coder",token==="pool"?"pool5":"tree5");
      $("study").scrollIntoView();
    }
    if(["cold-case","warm-case"].includes(token))example(token==="cold-case"?0:8192);
    $("swap").href=(ZH?"../index.html":"zh/index.html")+(links.includes(token)?"#"+token:"");
  }
  tryIt("unknown");hash();
  addEventListener("hashchange",hash);
})();
