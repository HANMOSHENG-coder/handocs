'use strict';
(() => {
 const el=id=>document.getElementById(id)
 const fmt=v=>v.toLocaleString('en-US')
 const mib=1024*1024, per=5
 const reasons={ready:'可排批',encrypted:'加密文件',too_large:'超过 512 MiB',too_many_pages:'超过 1,000 页',unreadable:'无法读取',empty:'空文件'}
 const positive=n=>Number.isSafeInteger(n)&&n>=0
 function verify(data){
  if(!data||data.schema!=='handocs.inventory.v1'||!Array.isArray(data.files)||data.files.length>100000||!positive(data.skipped))throw Error()
  const paths=new Set()
  let ready=0
  const files=data.files.map(({path,pages,bytes,status})=>{
   if(typeof path!=='string'||!path.toLowerCase().endsWith('.pdf')||path.length>4096||
     /(^[a-z]:|[\\\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069])/i.test(path)||path.split('/').some(segment=>['','.','..'].includes(segment))||
     paths.has(path)||!positive(bytes)||!(pages===null||positive(pages))||!Object.hasOwn(reasons,status))throw Error()
   if((status==='ready'&&!(pages>=1&&pages<=1000&&bytes>0&&bytes<=512*mib))||
      (status==='too_large'&&bytes<=512*mib)||(status==='too_many_pages'&&!(pages>1000)))throw Error()
   paths.add(path)
   return {path,pages,bytes,status,batch:status==='ready'?Math.floor(ready++/5)+1:null}
  })
  return {files,skipped:data.skipped}
 }
 function sample(){
  const files=Array.from({length:20},(_,i)=>({path:'技术手册/第'+String(i+1).padStart(2,'0')+'卷.pdf',pages:500,status:'ready',bytes:29182514}))
  files.push({path:'附件/图片附录.pdf',pages:null,bytes:482901,status:'encrypted'},
   {path:'附件/合订本.pdf',pages:1100,bytes:106292010,status:'too_many_pages'},
   {path:'附件/勘误.pdf',pages:0,bytes:0,status:'empty'})
  return {schema:'handocs.inventory.v1',files,skipped:0}
 }
 let records=[],filter='all',cursor=0,version=0
 function draw(){
  const keyword=el('query').value.trim().toLowerCase()
  const shown=records.filter(r=>(filter==='all'||(filter==='check'?r.status!=='ready':r.status==='ready'))&&r.path.toLowerCase().includes(keyword))
  let count=shown.length,steps=Math.max(1,Math.ceil(count/per))
  cursor=Math.min(Math.max(0,cursor),steps-1)
  const start=cursor*per,box=el('list')
  box.replaceChildren()
  for(const item of shown.slice(start,start+per)){
    const row=document.createElement('div')
    row.className='entry'
    for(const [i,s] of [item.path,item.pages===null?'未知':fmt(item.pages),item.batch||'—',reasons[item.status]].entries()){
     const field=document.createElement('span')
     if(i===3)field.className=item.batch?'ok':'attention'
     field.textContent=s
     row.append(field)
    }
    box.append(row)
  }
  if(!count)box.textContent=records.length?'没有符合条件的文件。':'清单中没有 PDF。'
  el('position').textContent=(cursor+1)+' / '+steps
  el('range').textContent=count?'显示 '+(1+start)+' – '+Math.min(start+per,count)+' 份，共 '+fmt(count)+' 份':'共 0 份'
  el('prev').disabled=cursor===0
  el('next').disabled=cursor>=steps-1
  for(const b of document.querySelectorAll('[data-filter]'))b.setAttribute('aria-pressed',String(b.dataset.filter===filter))
 }
 function fill(data,example){
  const parsed=verify(data)
  records=parsed.files
  el('error').hidden=true
  el('origin').textContent=example?'示例 · 20 份手册与 3 份异常附件':'本机 JSON'
  el('startOver').hidden=example
  el('download').disabled=!records.length
  const ready=records.filter(r=>r.batch),sum=ready.reduce((s,r)=>s+r.pages,0)
  el('numTotal').textContent=fmt(records.length)+' 份'
  el('numPages').textContent=fmt(sum)+' 页'
  el('numWarn').textContent=fmt(records.length-ready.length)+' 份'
  el('numBatches').textContent=fmt(Math.ceil(ready.length/5))+' 轮'
  el('caution').textContent=parsed.skipped?'另有 '+fmt(parsed.skipped)+' 个目录或条目被跳过，清单可能不完整。':''
  el('caution').hidden=!parsed.skipped
  el('query').value='';filter='all';cursor=0;draw()
 }
 const source=el('sourceFile')
 el('importList').onclick=()=>source.click()
 el('startOver').onclick=()=>{version++;source.value='';fill(sample(),true)}
 source.onchange=async()=>{
  const file=source.files[0]
  source.value=''
  if(!file)return
  const ticket=++version
  try{
   if(!/\.json$/i.test(file.name)||file.size>16*mib)throw Error()
   const data=JSON.parse(await file.text())
   if(ticket===version)fill(data,false)
  }catch{
   if(ticket!==version)return
   el('error').hidden=false
   el('error').textContent='导入失败，仍显示上次清单。请使用本机工具生成的 JSON，最多 16 MiB、10 万份文件，文件路径不能重复或含特殊控制字符。'
  }
 }
 for(const b of document.querySelectorAll('[data-filter]'))b.onclick=()=>{filter=b.dataset.filter;cursor=0;draw()}
 el('query').oninput=()=>{cursor=0;draw()}
 el('prev').onclick=()=>{cursor--;draw()}
 el('next').onclick=()=>{cursor++;draw()}
 function csvCell(x){
  let value=String(x??'')
  if(/^[\s\u0000-\u001f]*[=@+\-]/.test(value))value="'"+value
  return '"'+value.replaceAll('"','""')+'"'
 }
 function download(name,rows){
  const url=URL.createObjectURL(new Blob(['\ufeff',...rows.map(row=>row.map(csvCell).join(',')+'\r\n')],{type:'text/csv;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url;a.download=name
  document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),15000)
 }
 el('download').onclick=()=>{
  const rows=[['序号','相对路径','页数','字节数','清点结果','计划轮次','订单号','验收记录','下载核对']]
  records.forEach((r,i)=>rows.push([i+1,r.path,r.pages,r.bytes,reasons[r.status],r.batch,'','','']))
  download(el('startOver').hidden?'HanDocs-示例排批表.csv':'HanDocs-本机排批表.csv',rows)
 }
 for(const b of document.querySelectorAll('[data-use]'))b.onclick=()=>{
   for(const btn of document.querySelectorAll('[data-use]')){
    btn.setAttribute('aria-pressed',String(btn===b));el(btn.dataset.use).hidden=btn!==b
   }
 }
 for(const b of document.querySelectorAll('[data-copy]')){
  const original=b.textContent
  b.onclick=async()=>{
   const target=el(b.dataset.copy)
   try{await navigator.clipboard.writeText(target.textContent);b.textContent='已复制'}
   catch{const range=document.createRange();range.selectNodeContents(target);const sel=getSelection();sel.removeAllRanges();sel.addRange(range);b.textContent='内容已选中，请手动复制'}
   setTimeout(()=>b.textContent=original,2400)
  }
 }
 const val=id=>el(id).valueAsNumber
 function calc(){
  const n=val('fileN'),pages=val('pageN'),total=n*pages,devices=val('units')
  const valid=el('planner').matches(':valid')
  el('summary').textContent=valid?'约 '+fmt(total)+' 页，计划 '+fmt(Math.ceil(n/5))+' 轮提交，至少 '+fmt(Math.ceil(n/20))+' 个下载包。':'每份 1 至 1,000 页，最多 10 万份。'
  if(!valid||el('model').querySelector(':invalid')){el('floor').textContent='请检查输入。';return}
  const waves=Math.ceil(total/devices),sec=val('seconds'),net=val('weight')*.008/val('uplink')
  const time=Math.max(total*net+sec,(total-(waves-1)*devices)*net+waves*sec)
  const duration=s=>s>=3600?(s/3600).toFixed(2)+' 小时':s>=60?(s/60).toFixed(1)+' 分钟':s.toFixed(2)+' 秒'
  el('floor').textContent='单机连续识别约 '+duration(total*sec)+'。按 '+fmt(devices)+' 台设备发送和识别，理想合计约 '+duration(time)+'。'
 }
 el('estimator').oninput=calc
 el('planner').onsubmit=e=>{
  e.preventDefault()
  const rows=[['序号','预计页数','提交轮次','计划归档包','相对路径','订单号','验收记录','下载核对']]
  for(let i=0;i<val('fileN');i++)rows.push([i+1,val('pageN'),1+Math.floor(i/5),1+Math.floor(i/20),'','','',''])
  download('HanDocs-空白排批清单.csv',rows)
 }
 fill(sample(),true);calc()
})()
