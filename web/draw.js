// Only server-validated numerical values and known part identifiers enter SVG strings.
export const fmt = (n, digits=4) => String(Number(n.toPrecision(digits)));
export function value(n, unit, digits=4) {
  if (!n) return '0 ' + unit;
  const prefixes=['p','n','µ','m','','k','M','G'];
  const exponent=Math.max(-4,Math.min(3,Math.floor(Math.log10(Math.abs(n))/3)));
  return fmt(n / 1000**exponent, digits) + ' ' + prefixes[exponent+4]+unit;
}
export function part(k, n) {
  return value(n, {R:'Ω', C:'F', L:'H'}[k[0]]);
}
export function schematic(run) {
  const {parts:p, spec:{kind,vin}}=run;
  const stroke='#354061';
  const wire=d=>`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>`;
  const text=(x,y,t,c='',a='middle')=>`<text class="${c}" x="${x}" y="${y}" text-anchor="${a}">${t}</text>`;
  const node=(x,y)=>`<circle cx="${x}" cy="${y}" r="4" fill="${stroke}"/>`;
  const port=(x,y)=>`<circle cx="${x}" cy="${y}" r="5" fill="white" stroke="#6845ed" stroke-width="3"/>`;
  const ground=(x,y)=>wire(`M${x} ${y}v9m-13 0h26m-21 6h16m-11 6h6`);
  function component(k,x,y,vertical=false){
    const shape={
      R:'M-36 0h9l4-10 9 20 9-20 10 20 9-20 9 20 4-10h9',
      C:'M-36 0H-5M-5 -16V16M5 -16V16M5 0H36',
      L:'M-36 0h8a7 10 0 0 1 14 0a7 10 0 0 1 14 0a7 10 0 0 1 14 0a7 10 0 0 1 14 0h8'
    }[k[0]];
    const label=vertical?text(x+24,y-3,k,'','start')+text(x+24,y+17,part(k,p[k]),'part','start')
      :text(x,y-38,k)+text(x,y-19,part(k,p[k]),'part');
    return `<g transform="translate(${x} ${y}) rotate(${vertical?90:0})">${wire(shape)}</g>`+label;
  }
  let svg=`<svg viewBox="0 0 540 240" role="img" aria-label="${run.title} schematic">`;
  if(kind==='amplifier'){
    svg+=wire('M65 62H230M230 38V140L335 89ZM335 89H472M385 89V177H314M242 177H155V116H230M155 177H122M50 177H38V192');
    svg+=text(247,69,'+')+text(247,121,'−')+text(278,95,'A1');
    svg+=component('R2',278,177)+component('R1',86,177)+ground(38,192)+node(385,89)+node(155,177);
    svg+=port(65,62)+text(65,43,`${fmt(vin)} V`,'signal')+port(472,89)+text(472,70,'Vout','signal');
  } else {
    const filter=kind==='bandpass';
    const shunt={lowpass:'C1',highpass:'R1',bandpass:'R1',divider:'R2'}[kind];
    if(filter){
      svg+=wire('M82 72H134 M206 72H246 M318 72H462')+component('L1',170,72)+component('C1',282,72);
    }else{
      svg+=wire('M82 72H184 M256 72H462')+component(kind==='highpass'?'C1':'R1',220,72);
    }
    svg+=wire('M82 72V111M82 163V193H358V168M358 72V96');
    svg+=' <circle cx="82" cy="137" r="26" fill="#fff" stroke="#354061" stroke-width="2.5"/>';
    svg+=run.ac?wire('M65 137Q73 114 82 137T99 137'):wire('M76 126h12m-6 -6v12m-6 18h12');
    svg+=text(82,52,'Vin','signal')+text(119,142,`${fmt(vin)} V`,'part','start');
    svg+=ground(220,193)+node(220,193)+component(shunt,358,132,true);
    svg+=node(358,72)+port(462,72)+text(462,52,'Vout','signal');
  }
  return svg+'</svg>';
}

export function plot(run,mode,host,legend,readout) {
  const width=Math.max(270,host.clientWidth), height=width<460?224:251;
  const x0=width<460?43:57, x1=width-23, y0=24, y1=height-32;
  const ac=run.ac, wave=ac && mode==='wave', phase=mode==='phase', log=ac&&!wave;
  const unit=wave||!ac?'V':phase?'°':'dB';
  const xUnit=wave?'s':ac?'Hz':'V';
  const target=run.spec.target;
  const rows=wave?Array.from({length:241},(_,i)=>{
    const a=i*Math.PI/60;
    return [i/(120*target),run.readings.output*Math.sin(a+run.readings.phase*Math.PI/180),
      run.spec.vin*Math.sin(a)];
  }):run.plot.map(r=>[r[0],r[phase?2:1]]);
  const vals=rows.flatMap(r=>r.slice(1));
  const stepIdeal=(Math.max(...vals)-Math.min(...vals))/5;
  const power=10**Math.floor(Math.log10(stepIdeal));
  const dy=[1,2,2.5,5,10].find(n=>n*power>=stepIdeal)*power;
  const min=Math.floor(Math.min(...vals)/dy)*dy;
  const max=Math.ceil(Math.max(...vals)/dy)*dy;
  const X=i=>x0+(x1-x0)*i/(rows.length-1);
  const Y=y=>y1-(y1-y0)*(y-min)/(max-min);
  const line=(a,b,c,d,color='#e5e8f1',dash='')=>`<path d="M${a} ${b}L${c} ${d}" stroke="${color}" stroke-dasharray="${dash}"/>`;
  const label=(x,y,s,anchor='middle',c='')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" class="${c}">${s}</text>`;
  let svg=`<svg viewBox="0 0 ${width} ${height}" aria-hidden="true"><defs><linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#7153f0" stop-opacity=".16"/><stop offset="100%" stop-color="#7153f0" stop-opacity=".01"/></linearGradient></defs>`;
  for(let i=0;i<=Math.round((max-min)/dy);i++){
    const v=min+i*dy, y=Y(v);
    svg+=line(x0,y,x1,y)+label(x0-9,y+4,fmt(v,3),'end');
  }
  for(let i=0;i<=4;i++){
    const j=i*(rows.length-1)/4,x=X(j);
    svg+=line(x,y0,x,y1);
    if(width>420||i%2===0)svg+=label(x,height-10,value(rows[j][0],xUnit,3),i===4?'end':i===0?'start':'middle');
  }
  function path(j){return rows.map((r,i)=>`${i?'L':'M'}${X(i).toFixed(2)} ${Y(r[j]).toFixed(2)}`).join(' ')}
  const main=path(1);
  if(!wave)svg+=`<path d="${main} L${x1} ${y1} H${x0}Z" fill="url(#wash)"/>`;
  if(wave)svg+=`<path d="${path(2)}" stroke="#d6812c" stroke-width="1.8" stroke-dasharray="5 4" fill="none"/>`;
  svg+=`<path d="${main}" stroke="#6643ec" stroke-width="2.8" stroke-linecap="round" fill="none"/>`;
  if(log){
    const mid=X(60);
    svg+=line(mid,y0,mid,y1,'#d6812c','4 4')+label(mid,15,value(target,'Hz'),'middle','point');
  }
  host.innerHTML=svg+'<g id="marker"></g></svg>';
  legend.innerHTML=`<span>${wave||!ac?'Output (V)':phase?'Phase (°)':'Gain (dB)'}</span>`+
    (ac?`<span class="secondary">${wave?'Input (V)':'Target frequency'}</span>`:'');
  let selected=ac?(rows.length-1)/2:rows.length-1;
  const show=index=>{
    selected=Math.max(0,Math.min(rows.length-1,index));
    const r=rows[selected], x=X(selected), y=Y(r[1]);
    host.querySelector('#marker').innerHTML=line(x0,y,x,y,'#8979d2','3 4')+
      `<circle cx="${x}" cy="${y}" r="5" fill="#6643ec" stroke="white" stroke-width="2"/>`;
    readout.textContent=value(r[0],xUnit,5)+'   ·   '+fmt(r[1],5)+' '+unit+(wave?' out   ·   '+fmt(r[2],5)+' V in':'');
  };
  show(selected);
  host.onpointermove=e=>show(Math.round((e.clientX-host.getBoundingClientRect().left-x0)/(x1-x0)*(rows.length-1)));
  host.onkeydown=e=>{
    if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();show(selected+(e.key==='ArrowRight'?1:-1))}
  };
}
