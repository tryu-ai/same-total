const ledger = (() => {
  "use strict";
  const header = "run,task,attempt,elapsed_ms,input,cached,output,thinking,ok";
  const names = header.split(",");
  const sides = ["before", "after"];
  const limits = [[1,99999999],[1,1000],[0,86400000],[1,2000000],
                  [0,2000000],[0,2000000],[0,2000000],[0,1]];
  const fail = code => { throw new Error(code); };
  function parse(text) {
    if (text.length > 4000000) fail("size");
    const lines = text.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n").split("\n");
    if (lines[lines.length-1] === "") lines.pop();
    if (lines.shift() !== header) fail("header");
    if (lines.length < 2 || lines.length > 100000) fail("size");
    const entries = [];
    const tasks = [new Map(), new Map()];
    for (const line of lines) {
      if (line.length > 128 || !/^(?:before|after)(?:,(?:0|[1-9][0-9]{0,7})){8}$/.test(line)) fail("shape");
      const parts = line.split(",");
      const col = sides.indexOf(parts[0]);
      const r = {run: parts[0]};
      for(let j=1;j<names.length;j++){
        const v = Number(parts[j]);
        if(v < limits[j-1][0] || v > limits[j-1][1]) fail("range");
        r[names[j]] = v;
      }
      if(r.cached > r.input || (r.ok && !r.output)) fail("range");
      const prev = tasks[col].get(r.task);
      if(r.attempt !== 1+(prev?.attempt || 0) ||
         (prev && (prev.ok || prev.elapsed_ms > r.elapsed_ms))) fail("chain");
      tasks[col].set(r.task,r);
      entries.push(r);
    }
    if(tasks[0].size !== tasks[1].size ||
       [...tasks[0].keys()].some(id=>!tasks[1].has(id))) fail("pairs");
    return entries;
  }

  function totals(records, clock) {
    return sides.map(run=>{
      let total_units=0,thinking_units=0,attempts=0;
      const tasks = new Map();
      for (const r of records) {
        if(r.run !== run) continue;
        total_units += 40*(r.input-(r.cached||0))+2*(r.cached||0)+200*(r.output+r.thinking);
        thinking_units += 200*r.thinking;
        attempts++;
        tasks.set(r.task,r.ok?r[clock]:Infinity);
      }
      const times = [...tasks.values()].filter(Number.isFinite).sort((a,b)=>a-b);
      return {tasks:tasks.size, attempts,total_units,thinking_units,accepted:times.length,times,byId:tasks};
    });
  }
  function count(times,cut){
    let low=0, high=times.length;
    while(low<high){
      const i=(low+high)>>>1;
      if(times[i]<=cut) low=i+1;
      else high=i;
    }
    return low;
  }
  function compare(t,ms,paired){
    const info={deadline_ms:ms,currency:"USD",price_basis:"Gemini 4 Argon/Carbon Standard, 2026-12-14",cost_scale:10000000};
    for (const [i,k] of sides.entries()) {
      const {times,byId,...data}=t[i];
      info[k]={...data,delivered:count(times,ms)};
    }
    const a=info.before, b=info.after;
    if(paired){
      let both=0;
      for(const [id,time] of t[0].byId) if(time<=ms && t[1].byId.get(id)<=ms) both++;
      info.both=both;
      info.before_only=a.delivered-both;
      info.after_only=b.delivered-both;
      info.neither=a.tasks-(a.delivered+b.delivered-both);
    }
    const old=BigInt(a.total_units),now=BigInt(b.total_units);
    info.after_needed_to_match_unit_cost=a.delivered ? Number((now*BigInt(a.delivered)+old-1n)/old) : null;
    return info;
  }
  return {parse,totals,compare,count};
})();
