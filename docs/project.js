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
     paths.has(path.normalize("NFC"))||!positive(bytes)||!(pages===null||positive(pages))||!Object.hasOwn(reasons,status))throw Error()
   if((status==='ready'&&!(pages>=1&&pages<=1000&&bytes>0&&bytes<=512*mib))||
      (status==='too_large'&&bytes<=512*mib)||(status==='too_many_pages'&&!(pages>1000)))throw Error()
   paths.add(path.normalize("NFC"))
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
 let records=[],filter='all',cursor=0,manifest=null,active=null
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
 function csvCell(x){
  let value=String(x??'')
  if(/^[\s\u0000-\u001f]*[=@+\-]/.test(value))value="'"+value
  return '"'+value.replaceAll('"','""')+'"'
 }
 function download(name,rows){
  save(name,new Blob(['\ufeff',...rows.map(row=>row.map(csvCell).join(',')+'\r\n')],{type:'text/csv;charset=utf-8'}))
 }
 function save(name,blob){
  const url=URL.createObjectURL(blob)
  const a=document.createElement('a')
  a.href=url;a.download=name
  document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),15000)
 }
 el('download').onclick=()=>{
  const rows=[['序号','相对路径','页数','字节数','清点结果','计划轮次','订单号','验收记录','下载核对']]
  records.forEach((r,i)=>rows.push([i+1,r.path,r.pages,r.bytes,reasons[r.status],r.batch,'','','']))
  download(el('origin').textContent==='示例数据'?'HanDocs-示例排批表.csv':'HanDocs-本机排批表.csv',rows)
 }

 function scrollToPanel(id){
  el(id).focus({preventScroll:true})
  el(id).scrollIntoView({block:'start'})
 }
 function error(message){
  el('error').hidden=!message
  el('error').textContent=message
 }
 function showEstimate(useFiles){
  el('planner').hidden=useFiles
  el('blank').hidden=useFiles
  el('totals').hidden=!useFiles
  el('records').hidden=!useFiles
  el('manual').textContent=manifest&&!useFiles?'返回清单':'手动试算'
  el('origin').textContent=useFiles?manifest.origin:'手动试算'
  el('startOver').hidden=!manifest
  calc()
 }
 function fill(data,origin){
  const parsed=verify(data)
  const ready=parsed.files.filter(r=>r.batch)
  const pages=ready.reduce((s,r)=>s+r.pages,0)
  manifest={origin,ready:ready.length,pages,skipped:parsed.skipped}
  records=parsed.files
  el('download').disabled=!records.length
  el('numTotal').textContent=fmt(records.length)+' 份'
  el('numReady').textContent=fmt(ready.length)+' 份'
  el('numPages').textContent=fmt(pages)+' 页'
  el('numWarn').textContent=fmt(records.length-ready.length)+' 份'
  el('issues').hidden=records.length===ready.length
  el('numBatches').textContent=fmt(Math.ceil(ready.length/5))+' 轮'
  el('caution').textContent=parsed.skipped?'另有 '+fmt(parsed.skipped)+' 个目录或条目被跳过，清单可能不完整。':''
  el('caution').hidden=!parsed.skipped
  el('query').value='';filter='all';cursor=0;draw()
  el('records').open=false
  error('')
  showEstimate(true)
  scrollToPanel('estimates')
 }
 el('issues').onclick=()=>{
  el('records').open=true
  el('query').value=''
  const control=document.querySelector('[data-filter="check"]')
  control.click()
  control.focus({preventScroll:true})
  el('records').scrollIntoView()
 }
 el('exportList').onclick=()=>{
  const files=records.map(({path,pages,status,bytes})=>({path,pages,status,bytes}))
  const blob=new Blob([JSON.stringify({schema:'handocs.inventory.v1',skipped:manifest.skipped,files})],{type:'application/json'})
  if(blob.size>16*mib){
   el('exportWarning').hidden=false
   return
  }
  save('handocs-manifest.json',blob)
 }
 for(const b of document.querySelectorAll('[data-filter]'))b.onclick=()=>{filter=b.dataset.filter;cursor=0;draw()}
 el('query').oninput=()=>{cursor=0;draw()}
 el('prev').onclick=()=>{cursor--;draw()}
 el('next').onclick=()=>{cursor++;draw()}

 // Take the handles synchronously during drop. WebKit can return only part
 // of a directory per readEntries call, so drain it until the empty batch.
 function dropped(transfer){
  const handles=[]
  for(const item of transfer.items||[]){
   if(item.kind!=='file')continue
   const entry=item.webkitGetAsEntry?.()
   handles.push(entry||item.getAsFile())
  }
  return handles.length?handles:Array.from(transfer.files)
 }
 async function collect(handles,signal){
  const list=[]
  let skipped=0
  async function visit(item){
   signal.throwIfAborted()
   if(item?.isDirectory){
    const reader=item.createReader()
    while(true){
     const group=await new Promise((ok,fail)=>reader.readEntries(ok,fail))
     if(!group.length)break
     for(const child of group)await visit(child)
    }
    return
   }
   if(!item)throw Error('浏览器无法读取拖入的内容，请改用选择按钮。')
   const path=item.isFile?item.fullPath.replace(/^[/]/,''):item.webkitRelativePath||item.name
   if(!/\.(pdf|zip)$/i.test(path)||/(^|\/)\._|(^|\/)__MACOSX\//.test(path))return
   try{
    const file=item.isFile?await new Promise((ok,fail)=>item.file(ok,fail)):item
    list.push({file,path})
   }catch{skipped++}
   if(list.length>100000)throw Error('本次超过 10 万份文件，请分批选择。')
  }
  for(const item of handles)await visit(item)
  if(!list.length)throw Error('没有找到可读取的 PDF 或 ZIP，请检查文件和权限。')
  const data=await HanReader.read(list,{signal,onProgress:progress})
  data.skipped+=skipped
  if(!data.files.length)throw Error('没有找到 PDF。请检查 ZIP 内容，嵌套的 ZIP 需先解压。')
  return data
 }
 function progress({done=0,total=0}={}){
  el('status').textContent=total?'已清点 '+fmt(done)+' / '+fmt(total)+' 份 PDF':'正在查找 PDF…'
  const bar=el('reading').querySelector('progress')
  if(total){bar.max=total;bar.value=done}
  else bar.removeAttribute('value')
 }
 function busy(controller){
  active=controller
  el('pick').hidden=Boolean(active)
  el('reading').hidden=!active
  el('drop').classList.toggle('busy',Boolean(active))
  el('inventory').setAttribute('aria-busy',String(!!active))
  for(const name of ['demo','importList','manual','startOver'])el(name).disabled=!!active
  if(active){error('');progress()}
 }
 async function scan(items,json=false){
  active?.abort()
  const controller=new AbortController()
  busy(controller)
  try{
   let data
   if(json){
    if(!/\.json$/i.test(items[0].name)||items[0].size>16*mib)throw Error()
    data=JSON.parse(await items[0].text())
   }else data=await collect(items,controller.signal)
   if(controller.signal.aborted)return
   el('exportWarning').hidden=true
   fill(data,json?'本机 JSON':'本机文件')
  }catch(e){
   if(controller.signal.aborted)return
   const note=manifest?' 上次的清单已保留。':''
   const hint=json?'清单导入失败，请使用 HanDocs 生成的 JSON，最多 16 MiB、10 万份文件。':
    e.constructor===Error&&e.message?e.message:'读取失败，请检查文件、目录权限或清单格式。'
   error(hint+note)
  }finally{if(active===controller)busy(null)}
 }
 for(const [button,id] of [['importList','sourceFile'],['pickFolder','folder'],['pickFiles','files']]){
  const input=el(id)
  el(button).onclick=()=>input.click()
  input.onchange=()=>{
   const selected=Array.from(input.files)
   input.value=''
   if(selected.length)scan(selected,id==='sourceFile')
  }
 }
 el('cancel').onclick=()=>{
  active?.abort()
  busy(null)
  error('已取消本次清点。')
 }
 const drop=el('drop')
 for(const event of ['dragover','drop']){
  document.addEventListener(event,e=>{
   if(!Array.from(e.dataTransfer.types).includes('Files'))return
   e.preventDefault()
   const inside=drop.contains(e.target)
   drop.classList.toggle('over',inside&&event==='dragover')
   if(event==='dragover')e.dataTransfer.dropEffect=inside?'copy':'none'
   else if(inside)scan(dropped(e.dataTransfer))
  })
 }
 drop.ondragleave=e=>{if(!drop.contains(e.relatedTarget))drop.classList.remove('over')}
 el('demo').onclick=()=>fill(sample(),'示例数据')
 el('startOver').onclick=()=>{
  manifest=null;records=[];el('query').value='';el('list').replaceChildren()
  el('records').open=false
  error('');showEstimate(false);scrollToPanel('inventory')
 }
 el('manual').onclick=()=>{
  showEstimate(!!manifest&&!el('planner').hidden)
  scrollToPanel('estimates')
 }
 const agent=document.querySelector('[data-use="ai"]')
 agent.onclick=()=>{
  el('ai').hidden=!el('ai').hidden
  agent.setAttribute('aria-expanded',String(!el('ai').hidden))
  if(!el('ai').hidden)el('prepare').scrollIntoView({block:'nearest'})
 }
 if(location.hash==='#prepare')agent.click()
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

 function interval(lo,hi){
  const [unit,k]=hi>=86400?['天',86400]:hi>=3600?['小时',3600]:hi>=60?['分钟',60]:['秒',1]
  const format=v=>Number((v/k).toPrecision(3)).toLocaleString('zh-CN',{maximumSignificantDigits:3})
  return [...new Set([format(lo),format(hi)])].join('–')+' '+unit
 }
 function calc(){
  const manual=!el('planner').hidden
  const files=manual?val('fileN'):manifest.ready
  const pages=manual?files*val('pageN'):manifest.pages
  const valid=!manual||el('planner').checkValidity()
  const count=valid?fmt(pages)+' 页，计划 '+fmt(Math.ceil(files/5))+' 轮，至少 '+fmt(Math.ceil(files/20))+' 个批量下载包。':'请填写 1 至 10 万份、每份 1 至 1,000 页的整数。'
  el('summary').textContent=count
  const model=el('model')
  const fast=val('seconds'),slow=val('slow'),units=val('units')
  const invalid=!!model.querySelector(':invalid')||slow<fast
  el('savePlan').disabled=invalid||!valid||!pages
  el('floor').textContent=''
  if(el('savePlan').disabled){
   el('price').textContent=el('duration').textContent='—'
   el('basis').textContent=invalid?'请检查试算参数，最快用时不能大于最慢用时。':valid?'暂无可安排的页，请先检查文件。':'请检查上方的份数和页数。'
   return
  }
  const rate=val('rate')
  const amount=pages*Math.round(rate*1000)/1000
  // Pipelined FIFO dispatch. The last page must wait both for the upload
  // and for the previous page processed on that device.
  const net=val('weight')*.008/val('uplink')
  const waves=Math.ceil(pages/units)
  const runtime=sec=>Math.max(pages*net+sec,(pages-(waves-1)*units)*net+waves*sec)
  const cost='¥'+amount.toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:3})
  const time=interval(runtime(fast),runtime(slow))
  el('price').textContent=cost
  el('duration').textContent=time
  el('basis').textContent=`按每页 ${rate} 元、${fmt(units)} 台设备并行、单页 ${fast}–${slow} 秒估算。仅供规划，实际报价和交期需另行确认。`
  el('floor').textContent=`单机纯识别约 ${interval(pages*fast,pages*slow)}。${fmt(units)} 台设备并行时，仅发送页图就需要约 ${interval(pages*net,pages*net)}。`
  return {files,count,cost,time}
 }
 el('estimates').oninput=calc
 el('resetModel').onclick=()=>{
  for(const field of el('model').querySelectorAll('input'))field.value=field.defaultValue
  calc()
 }
 el('savePlan').onclick=()=>{
  const result=calc()
  if(!result)return
  const {files,count,cost,time}=result
  const lines=['# HanDocs 批量解析试算','',
   '依据　'+el('origin').textContent,
   '可安排　'+fmt(files)+' 份，'+count,
   '模拟费用　'+cost,
   '预计处理时间　'+time,'',el('basis').textContent,
   '每页图像 '+val('weight')+' KB，上行带宽 '+val('uplink')+' Mbps。',
   el('floor').textContent,
   '未计转图、排队、重试、回传及验收。交付格式可参考 Markdown、JSONL 和 Obsidian 样例。']
  if(el('planner').hidden)lines.splice(4,0,'另需检查 '+fmt(records.length-files)+' 份，跳过 '+fmt(manifest.skipped)+' 项。')
  save('HanDocs-批量试算.md',new Blob([lines.join('\n\n')+'\n'],{type:'text/markdown;charset=utf-8'}))
 }
 el('planner').onsubmit=e=>{
  e.preventDefault()
  const rows=[['序号','预计页数','提交轮次','计划归档包','相对路径','订单号','验收记录','下载核对']]
  for(let i=0;i<val('fileN');i++)rows.push([i+1,val('pageN'),1+Math.floor(i/5),1+Math.floor(i/20),'','','',''])
  download('HanDocs-空白排批清单.csv',rows)
 }
 showEstimate(false)
})()
