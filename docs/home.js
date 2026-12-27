'use strict'
;(()=>{
 const one=s=>document.querySelector(s)
 const all=s=>document.querySelectorAll(s)
 const fmt=n=>n.toLocaleString('en-US')
 const scaleButtons=all('[data-pages]'),power=one('#power')
 const initialText=one('#routeText').textContent
 let total=10000,count=10000

 // A schematic network. The markers illustrate density, not connected users.
 const globe=one('#globe'),ctx=globe.getContext('2d')
 const dark=matchMedia('(prefers-color-scheme:dark)')
 function network(){
  if(!ctx)return
  const ink=dark.matches?'196,227,213':'28,66,55',hot=dark.matches?'255,150,107':'223,67,17'
  const rgb=(c,a)=>'rgba('+c+','+a+')'
  const dot=(x,y,r,c)=>{ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=c;ctx.fill()}
  ctx.setTransform(2,0,0,2,600,346)
  ctx.clearRect(-300,-173,600,344)
  const r=140
  const orbit=(rx,ry,angle,alpha)=>{
   ctx.beginPath();ctx.ellipse(0,0,rx,ry,angle,0,Math.PI*2)
   ctx.strokeStyle=rgb(ink,alpha);ctx.lineWidth=.7;ctx.stroke()
  }
  ctx.setLineDash([2,4])
  orbit(250,64,-.30,.25)
  orbit(209,89,.55,.18)
  orbit(r+13,r+13,0,.21)
  ctx.setLineDash([])
  const wash=ctx.createRadialGradient(-58,-86,0,1,3,r)
  wash.addColorStop(0,rgb(ink,.006));wash.addColorStop(.75,rgb(ink,.024));wash.addColorStop(1,rgb(ink,.077))
  dot(0,0,r,wash)
  // Fibonacci sphere projects a fixed set of equidistant points onto the screen.
  const highlights=[1,12,135,1360,10000][+power.value]
  for(let i=0;i<10000;i++){
   const z=(i+.5)/10000,rr=r*Math.sqrt(1-z*z),phi=i*2.399963
   const phase=(i*2399)%10000
   const bright=phase<highlights && Math.sin(phi*8+z*4)+Math.cos(z*19+phi*3)>.32
   dot(rr*Math.cos(phi),rr*Math.sin(phi),.41+.73*z,rgb(bright?hot:ink,.16+z*.65))
  }
  const ports=[[-60,-35],[55,18],[67,-67],[-85,57],[6,109],[-20,-109],[96,69],[110,-16],[-25,24],[-102,-41],[6,-29],[12,60]]
  const edges=[[0,1,-88],[2,8,27],[8,4,12],[3,5,-68],[6,0,-68],[7,3,81],[9,4,112],[1,2,22],[5,6,-134],[11,7,26],[10,3,8],[9,2,-131],[4,7,83],[2,11,89]]
  for(const [u,v,d] of edges.slice(0,[0,3,6,10,14][+power.value])){
   const [x,y]=ports[u],[x1,y1]=ports[v]
   ctx.beginPath();ctx.moveTo(x,y)
   ctx.quadraticCurveTo((x1+x)/2+Math.sign(x1)*d*.57,(y+y1)/2+d,x1,y1)
   ctx.strokeStyle=rgb(hot,.64);ctx.lineWidth=1.1;ctx.stroke()
  }
  for(const [x,y] of ports.slice(0,[1,5,8,10,12][+power.value])){
   dot(x,y,9,rgb(hot,.13));dot(x,y,5.4,dark.matches?'#202522':'#fffefa');dot(x,y,3.8,rgb(hot,1))
  }
  ctx.strokeStyle=rgb(hot,.86)
  ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(-60,-35);ctx.lineTo(-136,-111);ctx.lineTo(-193,-111);ctx.stroke()
  dot(-193,-111,2,rgb(hot,1))
  for(const x of [-269,269])for(const y of [-133,133]){
   if(y<0&&x<0)continue
   ctx.fillStyle=rgb(ink,.36);ctx.fillRect(x-4,y,9,1);ctx.fillRect(x,y-4,1,9)
  }
 }
 function scale(){
  count=10**Number(power.value)
  const waves=Math.ceil(total/count)
  one('#nodeN').textContent=fmt(count)
  power.setAttribute('aria-valuetext',fmt(count)+' 台')
  for(const b of scaleButtons)b.setAttribute('aria-pressed',String(+b.dataset.pages===total))
  for(const b of all('[data-tick]'))b.setAttribute('aria-pressed',String(b.dataset.tick===power.value))
  one('#waveText').textContent=fmt(total)+' 页 ÷ '+fmt(count)+' 台'
  one('#passN').textContent=fmt(waves)+' 轮识别'
  network()
 }
 power.oninput=scale
 for(const b of scaleButtons)b.onclick=()=>{total=Number(b.dataset.pages);scale()}
 for(const b of all('[data-tick]'))b.onclick=()=>{power.value=b.dataset.tick;scale()}
 dark.addEventListener('change',network)
 scale()
 const model=one('#model'),plan=one('#planner')
 const number=id=>one('#'+id).valueAsNumber
 const time=value=>value<.01?'不足 0.01 秒':fmt(Math.round(value*100)/100)+' 秒'
 function estimate(){
  const target=one('#floor')
  if(!model.matches(':valid')){target.textContent='请按输入框要求填写正数。';return}
  const n=number('pages'),waves=Math.ceil(n/number('units'))
  const seconds=number('seconds'),ocr=waves*seconds,perPage=number('weight')*.008/number('uplink')
  // Completion of page i is max(i * perPage, completion[i - units]) + seconds.
  // The unrolled terms are linear, so their maximum is at an endpoint.
  const send=n*perPage,lastWave=n-(waves-1)*number('units')
  const elapsed=Math.max(send+seconds,lastWave*perPage+ocr)
  target.replaceChildren()
  for(const [label,value] of [['单机连续识别',time(n*number('seconds'))],['并行识别 · '+fmt(waves)+' 轮',time(ocr)],['平台发送页面',time(send)],['发送与识别合计（约）',time(elapsed)]]){
   const row=document.createElement('div'),val=document.createElement('b')
   val.textContent=value;row.append(label,val);target.append(row)
  }
 }
 model.oninput=estimate
 model.onreset=()=>requestAnimationFrame(estimate)
 model.onsubmit=e=>e.preventDefault()
 function planSummary(){
  const n=number('fileN'),pages=number('pageN')
  one('#summary').textContent=plan.matches(':valid')?
   '约 '+fmt(n*pages)+' 页 · 每轮 5 份，分 '+fmt(Math.ceil(n/5))+' 轮提交。按份数预计归档 '+fmt(Math.ceil(n/20))+' 包。':
   '请输入 1 至 100,000 份，每份 1 至 1,000 页。'
 }
 plan.oninput=planSummary
 plan.onsubmit=e=>{
  e.preventDefault()
  const n=number('fileN'),pages=number('pageN')
  if(!plan.reportValidity())return
  const lines=['\uFEFF计划文件序号,预计页数,提交轮次,计划归档包,文件名,订单号,验收记录,保存核验\r\n']
  for(let i=0;i<n;i++)lines.push([i+1,pages,1+Math.floor(i/5),1+Math.floor(i/20)].join(',')+',,,,\r\n')
  const url=URL.createObjectURL(new Blob(lines,{type:'text/csv;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url;a.download='HanDocs-'+n+'份-排批清单.csv';a.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
 }
 for(const button of all('button[data-show]'))button.addEventListener('click',()=>{
  const id=button.dataset.show
  if(id==='estimate'){
   one('#units').value=count
   one('#pages').value=total
   estimate()
  }
  if(id==='plan'){
   one('#fileN').value=total/500
   one('#pageN').value=500
   planSummary()
  }
  document.getElementById(id).showModal()
 })
 for(const b of all('.close'))b.addEventListener('click',()=>b.closest('dialog').close())
 for(const dialog of all('dialog'))dialog.addEventListener('click',e=>{
  if(e.target!==dialog)return
  const r=dialog.getBoundingClientRect()
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()
 })
 for(const b of all('.choice button'))b.addEventListener('click',()=>{
  const peers=b.dataset.route==='peers'
  one('#diagram').dataset.route=b.dataset.route
  for(const v of all('.choice button'))v.setAttribute('aria-pressed',String(v===b))
  one('#deviceA').textContent=peers?'Mac':'平台设备'
  one('#loadA').textContent=peers?'22 页':'32 页'
  one('#routeText').textContent=peers?
   initialText:
   '流程示意 · 平台处理全部 32 页，不将页面派发给外部设备。'
 })

 const text=one('#resultText'),scan=one('#scan')
 const inspections=[
  {text:text.textContent, fields:['742619','58.6 kW','正常']},
  {text:one('#sheet2').content.textContent,fields:['835267','63.2 kW','待复核']}
 ]
 for(const btn of all('[data-sheet]'))btn.addEventListener('click',()=>{
  const n=Number(btn.dataset.sheet)
  const record=inspections[n-1], [device,power,status]=record.fields
  for(const b of all('[data-sheet]'))b.setAttribute('aria-pressed',String(b===btn))
  text.textContent=record.text
  text.scrollTop=0
  scan.src='./sample/page-'+n+'.png'
  scan.alt='第 '+n+' 页扫描件，设备 '+device+'，输出功率 '+power+'，运行状态'+status
  one('#fields').textContent=record.fields.join('　·　')
 })
 one('#seeTrial').addEventListener('click',()=>one('#guide').close())
})()
