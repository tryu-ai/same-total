const compareCache=(()=>{
  "use strict";
  const fail=(why)=>{throw new Error(why)};
  const safe=(n,lo,hi)=>Number.isSafeInteger(n)&&n>=lo&&n<=hi;
  function read(text){
    if(text.length>4000000)fail("size");
    const rows=text.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n").split("\n");
    if(rows[rows.length-1]==="")rows.pop();
    if(rows.shift()!=="input,cached")fail("header");
    if(!rows.length||rows.length>200000)fail("size");
    let I=0,R=0,W=0,N=0;
    const v=new Int32Array(rows.length);
    for(let j=0;j<rows.length;j++){
      const parts=/^([1-9][0-9]{0,6}),(0|[1-9][0-9]{0,6})$/.exec(rows[j]);
      if(!parts)fail("shape");
      const p=+parts[1],r=+parts[2];
      if(p>2000000||r>p||(p<4096&&r>0))fail("range");
      I+=p;R+=r;v[j]=p;
      if(p>=4096){N++;W+=p-r;}
    }
    return {totals:{calls:rows.length,at_floor:N,input:I,reads:R,write_cap:W},sizes:v};
  }
  function combine(a,b=null){
    if(b!==null&&(a.sizes.length!==b.sizes.length||a.sizes.some((n,j)=>n!==b.sizes[j])))fail("order");
    return {...a.totals,off_reads:b?b.totals.reads:null};
  }
  function project(totals,writes=null){
    const {input:i,reads:r,write_cap:cap,off_reads:s}=totals;
    if(!safe(i,1,400000000000)||!safe(r,0,i)||!safe(cap,0,i-r))fail("total");
    if(s!==null&&!safe(s,0,i))fail("off");
    if(writes!==null&&!safe(writes,0,cap))fail("write");
    const min=writes??0,max=writes??cap;
    const base=20*(i-r)+r;
    const on=[base+5*min,base+5*max];
    const off=[20*i-19*(s??r),20*i-19*(s??0)];
    const lo=on[0]-off[1],hi=on[1]-off[0];
    const direction=lo>0?"off":hi<0?"on":lo===0&&hi===0?"equal":
      hi===0?"on_or_equal":lo===0?"off_or_equal":"depends";
    return {...totals,assumed_writes:writes,base20_same_reads:base,on20:on,off20:off,
      on_minus_off20:[lo,hi],direction,
      max_writes_for_no_increase:s!==null&&r>=s?Math.floor(19*(r-s)/5):null,
      extra_reads_for_strict_saving:writes===null?null:1+Math.floor(5*writes/19),scale:20};
  }
  return {read,combine,project};
})();
