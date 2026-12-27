'use strict';
(() => {
 const one=s=>document.querySelector(s), all=s=>document.querySelectorAll(s)
 const animation=one('.scene'), button=one('#motion')
 button.onclick=()=>{
   const paused=animation.classList.toggle('paused')
   button.lastChild.textContent=paused?'继续':'暂停'
   button.setAttribute('aria-label',paused?'继续流程演示':'暂停流程演示')
 }
 if('IntersectionObserver'in window){
  new IntersectionObserver(entries=>animation.classList.toggle('asleep',!entries[0].isIntersecting)).observe(animation)
 }
 const cases={
  review:[['手册 042.pdf','第 58 页','复核表格中的功率单位，确认后归档。'],['手册 096.pdf','第 106 页','扫描边缘模糊，需要对照原页核对编号。']],
  missing:[['手册 168.pdf','未入库','文件已加密。请取得授权，补充可读取的原件。其余文件无需重传。']],
  delivered:[['手册 001.pdf','500 / 500 页','已核对页序，交付 Markdown 和原页索引。'],['另有 196 份已交付','共 197 份','交付清单记录每份文件的验收状态和保存位置。']]
 }
 function show(group){
   for(const b of all('[data-tab]'))b.setAttribute('aria-pressed',String(b.dataset.tab===group))
   const holder=document.createElement('div')
   for(const [name,page,note] of cases[group]){
     const line=document.createElement('div'),title=document.createElement('strong'),state=document.createElement('small'),info=document.createElement('div')
     line.className='record-head';info.className='note'
     title.textContent=name;state.textContent=page;info.textContent=note
     line.append(title,state);holder.append(line,info)
   }
   one('#records').replaceChildren(holder)
 }
 for(const b of all('[data-tab]'))b.onclick=()=>show(b.dataset.tab)
 show('review')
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

})()
