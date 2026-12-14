(() => {
  const $ = id => document.getElementById(id);
  const T = (en,zh) => ZH?zh:en;
  const put = (id,s) => $(id).textContent=s;
  const fmt = x=>x.toLocaleString(ZH?"zh-CN":"en-US");
  const usd = n => "$"+n.toFixed(n>=1?4:7);
  const secs = ms=>fmt(ms/1000)+T(" s"," 秒");
  const el = (name,txt="")=>{const x=document.createElement(name); x.textContent=txt; return x;};
  let state="trace", method="elapsed_ms", t, report, cut=400000, ticket=0;
  const range=$("seconds"), file=$("file"), exact=$("ms");
  const trace={elapsed_ms:ledger.totals(TRACE,"elapsed_ms"),update_ms:ledger.totals(TRACE,"update_ms")};
  const labels = ()=>state==="trace"?["Argon","Carbon"]:[T("Before","切换前"),T("After","切换后")];
  const badge = ()=> state==="trace"?T("One puzzle · 10 runs","一题 · 十次作答"): state==="demo"?T("Invented example","虚构样本"):T("Your local CSV","本地 CSV");
  const clockLabel = ()=>state==="trace"?(method==="elapsed_ms"?T("First observed","首次查到"):T("Server update","服务端更新")):T("Task elapsed time","任务累计耗时");
  const info = ()=>badge()+"　/　"+clockLabel()+" ≤ "+secs(cut);
  const percent = (a,b)=>(100*a/b).toFixed(2)+"%";
  const sign = n=>n>0?"+":n<0?"−":"";
  const drift = (a,b)=>sign(b-a)+percent(Math.abs(b-a),a);
  const err = {
    size:T("Use at most 4 MB and 2 to 100,000 data rows.","上限 4 MB，需 2 到 10 万行数据。"),
    header:T("Use the exact nine-column header in the example.","请使用示例中的九列表头和顺序。"),
    shape:T("Use before or after and eight unsigned decimal integers. No spaces, blank rows or padded zeros.","每行填 before 或 after 和八个非负整数，去掉空格、空行和前导零。"),
    range:T("Check limits, accepted outputs and cached counts.","请核对数值范围、合格回答的输出和命中数。"),
    chain:T("Check retry numbers, cumulative times and attempts after acceptance.","请核对重试编号、累计耗时，合格后不能再试。"),
    pairs:T("Both sides must have exactly the same task numbers.","两轮必须使用完全相同的任务序号。"),
    io:T("Cannot read this UTF-8 file.","无法读取，请核对 UTF-8 编码。"),
    time:T("Use an integer cutoff of 1 to 86,400,000 ms.","请输入 1 到 86,400,000 的整数毫秒。")
  };

  function marks(d,i) {
    const n=$(`marks${i}`);
    n.replaceChildren();
    if(d.tasks<=12){
      for(let j=0;j<d.tasks;j++){
        const dot=el("span");
        dot.className=j<d.delivered?"done":j<d.accepted?"late":"failed";
        n.append(dot);
      }
    }else{
      for (const [c,v] of [["done",d.delivered],["late",d.accepted-d.delivered],["failed",d.tasks-d.accepted]]){
        if(!v)continue;
        const dot=el("span");dot.className=c;dot.style.flex=String(v);
        n.append(dot);
      }
    }
  }

  function warnings(problem){
    const valid=!problem;
    $("error").hidden=valid;
    put("error",valid?"":problem);
    for(const id of ["save","print"])$(id).disabled=!valid;
    $("sheet").replaceChildren();
    put("won","");put("lost","");
    $("cases").hidden=true;
    $("link").hidden=true;
    $("link").removeAttribute("href");
    if(valid)return;
    report=null;
    for (const k of ["num","answer","clocknote","caption","basis","match","overlap","live"])put(k,"");
    for (const k of ["del","unit","pass","label","marks"])for(const i of [0,1])put(k+i,"—");
    for (const n of document.querySelectorAll(".report td"))n.textContent="—";
  }
  function draw(){
    if(!t)return;
    warnings("");
    const names=labels(),paired=state!=="trace";
    report=ledger.compare(t,cut,paired);
    const a=report.before,b=report.after;
    if(state!=="local"){
      const slug=state==="demo"?"demo-"+cut:(method==="elapsed_ms"?"poll-":"update-")+cut/1000;
      $("link").href="#"+slug;
      $("link").hidden=false;
    }
    if(paired && (report.before_only||report.after_only)){
      $("cases").hidden=false;
      const lost=[],won=[];
      for(const [id,ms] of t[0].byId){
        const hit=ms<=cut,other=t[1].byId.get(id)<=cut;
        if(hit&&!other&&lost.length<50)lost.push(id);
        if(other&&!hit&&won.length<50)won.push(id);
      }
      put("lost",T("Lost · ","丢掉　")+(lost.join(", ")||"—"));
      put("won",T("Gained · ","补回　")+(won.join(", ")||"—"));
    }else $("cases").open=false;
    put("num",secs(cut));
    range.value=paired?cut:cut/1000;
    range.setAttribute("aria-valuetext",secs(cut));
    for (const n of document.querySelectorAll("[data-time]"))n.setAttribute("aria-pressed",String(+n.dataset.time===cut));
    for (const n of document.querySelectorAll("[data-clock]"))n.setAttribute("aria-pressed",String(n.dataset.clock===method));
    for (const [i,d] of [a,b].entries()){
      const unit=d.delivered?usd(d.total_units/10000000/d.delivered):"—";
      put("side"+i,names[i]);put("col"+i,names[i]);
      put("pass"+i,T(`${fmt(d.accepted)} passed`,`合格 ${fmt(d.accepted)}`));
      const del=$("del"+i);
      del.replaceChildren(el("span",fmt(d.delivered)),el("small"," / "+fmt(d.tasks)));
      if(d.tasks>=100)del.classList.add("compact");else del.classList.remove("compact");
      put("label"+i,T("accepted on time","按时合格"));
      marks(d,i);
      put("unit"+i,unit);
      put("tasks"+i,fmt(d.tasks)); put("attempts"+i,fmt(d.attempts));
      put("sum"+i,usd(d.total_units/10000000));
      put("share"+i,percent(d.thinking_units,d.total_units));
      put("ok"+i,fmt(d.accepted));put("late"+i,fmt(d.accepted-d.delivered));
      put("fails"+i,fmt(d.tasks-d.accepted));put("hit"+i,fmt(d.delivered));
      put("mean"+i,unit);
    }
    put("caption",info());
    const diff=drift(a.total_units,b.total_units);
    const per=a.delivered&&b.delivered?drift(a.total_units/a.delivered,b.total_units/b.delivered):"—";
    const money=T(`Total ${diff} · Cost / on time ${per}`,`总费用 ${diff}　每次按时合格成本 ${per}`);
    if(!paired){
      const count=k=>trace[k].map(s=>ledger.count(s.times,cut));
      const [x,y]=count("update_ms"),[u,v]=count("elapsed_ms");
      put("answer",T(`Updated by cutoff　${x} vs ${y}　→　Observed　${u} vs ${v}`,`按更新算　${x} 比 ${y}　→　按查到算　${u} 比 ${v}`));
      put("clocknote",method==="elapsed_ms"?T("Counts when the polling program first saw a finished result.","用轮询程序第一次拿到完整结果的时间。"):T("Server timestamp, measured from client submission. Clock offsets can matter.","由提交算到服务端更新，可能受机器时钟差影响。"));
      put("basis",T("Real public runs, November 10, 2026. The 400 s example was chosen afterwards. All ten passed eventually. See the full sweep below.","2026 年 11 月 10 日公开实测。十次最终都答对。400 秒是事后挑的例子，完整区间见下。"));
      put("overlap",money);
      updateTrails();
    } else {
      put("answer",money);
      put("clocknote",T("A result counts only when accepted by the cutoff. Costs stay fixed.","只计期限内合格的任务，所有已发生的调用费用保持不变。"));
      put("basis",T("Each colored segment is an on-time result. Stripes show accepted late results. An empty segment means failure. Above 12 tasks, lengths show proportions.","实色为按时合格，斜线为合格但迟到，空白为未通过。超过 12 个任务时改按比例展示。"));
      put("overlap",T(`On time on both sides ${fmt(report.both)} · Lost ${fmt(report.before_only)} · Gained ${fmt(report.after_only)} · Neither ${fmt(report.neither)}`,
          `两轮都按时合格 ${fmt(report.both)}　丢掉 ${fmt(report.before_only)}　补回 ${fmt(report.after_only)}　两轮都没赶上 ${fmt(report.neither)}`));
    }
    const need=report.after_needed_to_match_unit_cost;
    let note=need===null?T("No on-time result in the first group. Unit costs cannot be compared.","第一组没有按时合格的结果，无法比较单位成本。"):
       T(`At this spend, ${names[1]} needs ${fmt(need)} on-time passes to match or beat ${names[0]} on unit cost.`,
         `保持这批费用，${names[1]}至少要按时合格 ${fmt(need)} 次，单位成本才不高于${names[0]}。`);
    if(need!==null && need>b.accepted)note+=" "+T("Even all its accepted results would fall short.","即使所有已合格结果都赶上，也不够。");
    else if(need && need>b.delivered)note+=" "+T(`Short by ${fmt(need-b.delivered)}.`,`当前还差 ${fmt(need-b.delivered)} 次。`);
    put("match",note);
    put("live",info()+T(`. ${a.delivered} vs ${b.delivered}.`,`。按时合格 ${a.delivered} 比 ${b.delivered}。`));
  }

  function start(mode,records,focus=true){
    ticket++;
    $("cases").open=false;
    state=mode;method="elapsed_ms";file.value="";
    const paired=mode!=="trace";
    t=paired?ledger.totals(records,"elapsed_ms"):trace[method];
    $("timeline").hidden=paired;$("clock").hidden=paired;
    $("precise").hidden=!paired;
    $("reset").hidden=!paired;$("demo").hidden=mode==="demo";
    put("title",paired?T("How many tasks made it?", "多少任务按时交付？"):T("Five correct. How many on time?","五次都答对，几次赶得上？"));
    put("lead",paired?T("Move the deadline. Compare accepted work per dollar, with all billed attempts included.","移动交付线，看每次按时合格要花多少钱。包含所有已计费的调用。"):T("One Sudoku, five tries per model. Move the cutoff. Then switch clocks.","同一道数独，每款模型各试五次。移动交付线，再换一种计时方式。"));
    put("kind",badge());put("tag",paired?T("Paired","配对"):T("Unpaired","不配对"));
    const max=paired?records.reduce((m,r)=>Math.max(m,r.elapsed_ms),1):900000;
    cut=paired?(mode==="demo"?10000:max):400000;
    range.min=paired?1:350; range.max=paired?Math.max(1000,max):900;
    put("low",secs(paired?1:350000));put("high",secs(paired?+range.max:900000));
    exact.value=paired?String(cut):"";
    $("presets").replaceChildren();
    const prefs=!paired?[390000,400000,420000,600000,900000]:mode==="demo"?[10000,12000,20000,max]:[Math.max(1,Math.floor(max/2)),max];
    for(const ms of new Set(prefs)){
      const n=el("button",secs(ms));n.dataset.time=ms;
      n.onclick=()=>{cut=ms;exact.value=ms;draw();};
      $("presets").append(n);
    }
    draw();
    if (focus)goTop();
  }
  function goTop(){
    $("play").scrollIntoView({block:"start"});
    range.focus({preventScroll:true});
  }
  function loadDemo(){start("demo",ledger.parse(DEMO));}
  $("demo").onclick=$("try").onclick=loadDemo;
  $("clear").onclick=$("reset").onclick=()=>start("trace");
  for (const n of document.querySelectorAll("[data-clock]"))n.onclick=()=>{
    if(state!=="trace")return;
    method=n.dataset.clock;t=trace[method];draw();
  };
  range.oninput=()=>{cut=+range.value*(state==="trace"?1000:1);exact.value=cut;draw();};
  exact.oninput=()=>{
    if(state==="trace")return;
    if(!/^[1-9][0-9]{0,7}$/.test(exact.value)||+exact.value>86400000){warnings(err.time);return;}
    cut=+exact.value;
    if(+range.max<cut){range.max=cut;put("high",secs(cut));}
    draw();
  };

file.onchange=async()=>{
    const input=file.files[0]; if(!input)return;
    const stamp=++ticket;
    t=null;warnings(T("Reading locally…","正在本机读取…"));
    try{
      if(input.size>4000000)throw new Error("size");
      const raw=new TextDecoder("utf-8",{fatal:true}).decode(await input.arrayBuffer());
      if(stamp!==ticket)return;
      start("local",ledger.parse(raw));
    }catch(e){
      if(stamp!==ticket)return;
      start("trace",null,false);
      warnings((Object.hasOwn(err,e.message)?err[e.message]:err.io)+" "+T("No data imported. Change the cutoff to return to the puzzle.","未导入，移动交付线可回到数独。"));
      goTop();
    }
  };
  function download(text,mime,name){
    const url=URL.createObjectURL(new Blob([text],{type:mime}));
    const a=el("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  $("template").onclick=()=>download(DEMO+"\n","text/csv;charset=utf-8","paired-attempts.csv");
  $("save").onclick=()=>{
    if(!report)return;
    const out={...report,source:state,paired:state!=="trace",clock:method,
       labels:state==="trace"?["Argon","Carbon"]:["before","after"],
       scope:"Text only. Includes all recorded attempts. No January cache-write premium."};
    download(JSON.stringify(out,null,2)+"\n","application/json","deadline-summary.json");
  };

  function sheet(){
    const page=$("sheet");page.replaceChildren();
    if(!report)return;
    const note=el("p",info());
    const remit=el("p",T("Same cost basis across all calls. USD per million tokens: input 4, cached input 0.20, output including thought 20. No tool fees. Reclassification, not a rerun.","计入整批调用。每百万 token 美元原价为输入 4、命中 0.20、含思考输出 20。未含工具费用。调节交付线只重分类。"));
    const caution=el("p",state==="trace"?T("One public Sudoku repeated. 400 s chosen afterwards. Server timing crosses two clocks. Source gnana70, MIT.","一题重复作答，400 秒为事后举例，更新口径跨两台时钟。来源 gnana70，MIT。"):T("Confirm identical tasks, acceptance rules, versions and all retries before using results.","请核对任务、验收、实际版本和全部重试。"));
    const table=document.querySelector(".report").cloneNode(true);
    for(const node of table.querySelectorAll("[id]"))node.removeAttribute("id");
    page.append(el("h2",T("Deadline · Gemini 4","交付线 · Gemini 4")),note,table,
      el("p",$("match").textContent),el("p",$("overlap").textContent),remit,caution,
      el("p","tryu-ai.github.io/same-total/tokens/switch/　·　2026.12.14"));
  }
  addEventListener("beforeprint",sheet);
  addEventListener("afterprint",()=>$("sheet").replaceChildren());
  $("print").onclick=()=>{if(report){sheet();window.print();}};

  const xPct=ms=>(ms-350000)*100/550000;
  function initTrails(){
    const box=$("trails");
    const body=$("ten").querySelector("tbody");
    for (const r of TRACE){
      const name=(r.run==="before"?"Argon":"Carbon")+" "+r.task;
      const tr=el("tr"),th=el("th",name);th.scope="row";
      tr.append(th,el("td",(r.update_ms/1000).toFixed(1)),el("td",(r.elapsed_ms/1000).toFixed(1)));
      body.append(tr);
      const row=el("div");row.className="track "+r.run;
      const rail=el("div"), bar=el("span"), marker=el("b"),label=el("strong",name);
      bar.style.left=xPct(r.update_ms)+"%";
      bar.style.width=(xPct(r.elapsed_ms)-xPct(r.update_ms))+"%";
      rail.append(bar,marker);
      row.append(label,rail,el("small",secs(r.elapsed_ms)));
      box.append(row);
    }
    const axis=el("div");axis.className="axis";
    for(const ms of [350000,500000,700000,900000]){
      const a=el("small",secs(ms));a.style.left=xPct(ms)+"%";axis.append(a);
    }
    box.append(axis);
  }
  function updateTrails(){
    const rows=$("trails").querySelectorAll(".track");
    rows.forEach((row,i)=>{
      const r=TRACE[i];
      row.querySelector("b").style.left=xPct(cut)+"%";
      row.querySelector("small").textContent=(r[method]<=cut?"✓ ":"")+secs(r[method]);
    });
  }

  function jump(){
    const m=/^#(demo|poll|update)-([1-9][0-9]{0,7})$/.exec(location.hash);
    if(!m||state==="local")return;
    const value=+m[2];
    if(m[1]==="demo" && value<=86400000){
      start("demo",ledger.parse(DEMO),false); exact.value=value; exact.oninput();
    }else if(m[1]!=="demo"&&value>=350&&value<=900){
      start("trace",null,false);
      method=m[1]==="update"?"update_ms":"elapsed_ms"; t=trace[method];
      cut=value*1000;draw();
    }
  }
  initTrails();
  start("trace",null,false);
  jump();
  addEventListener("hashchange",jump);
  addEventListener("pagehide",()=>{if(state==="local")start("trace",null,false);});
})();
