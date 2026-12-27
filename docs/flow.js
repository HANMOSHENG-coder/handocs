'use strict';
(() => {
  const {film,pose,alpha,set,ease,pop,clamp}=HanMotion
  const pi=Math.PI
  const stages=['laptop','desktop','server','server','desktop','laptop']

  // Each pair of paths shares a starting point inside the folder. Using the
  // same cubic for the trail and the moving page keeps them aligned at any size.
  function route(i,small){
    const side=i<3?-1:1, row=i%3-1
    const [w,h]=small?[680,462]:[1120,366]
    const cx=w/2,cy=h/2
    const dx=side*(small?(row?168:261):(row?303:459))
    const dy=row*(small?164:114)
    const d=row?1:0
    const p0=[cx+side*26,cy-18]
    const p1=[cx+dx*(d?.26:.31),cy+(row?dy*.22:-44)]
    const p2=[cx+dx*(d?.52:.69),cy+(row?dy*1.14:26)]
    const p3=[cx+dx,cy+dy]
    const path=`M${p0} C${p1} ${p2} ${p3}`
    function point(u){
      const v=1-u
      const at=j=>v*v*v*p0[j]+3*v*v*u*p1[j]+3*v*u*u*p2[j]+u*u*u*p3[j]
      return [at(0),at(1)]
    }
    return {path,point,x:p3[0],y:p3[1],side,row}
  }

  function device(kind){
    const [x,top,width,height]={
      laptop:[-58,-44,116,72],desktop:[-68,-53,136,69],server:[-61,-41,122,79],
    }[kind]
    return `<g class="unit">
      <ellipse class="glow" rx="113" ry="88" fill="url(#afterglow)"/>
      <use href="#art-${kind}"/>
      <g class="sweep" data-top="${top}" data-height="${height}">
        <rect x="${x}" y="-15" width="${width}" height="15" fill="url(#light)"/>
        <path d="M${x} 0h${width}" stroke="#15ba9c" stroke-width="4" opacity=".66" stroke-linecap="round"/>
        <path d="M${x} 0h${width}" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
      </g>
      <use class="tick" href="#art-ok"/>
    </g>`
  }

  function build(svg,small){
    const [cx,cy]=small?[340,231]:[560,183]
    const lines=stages.map((_,i)=>route(i,small))
    const glints=[[-130,-67,1],[99,-96,.7],[130,29,1.15],[-104,81,.65]]
    set(svg,'viewBox',`0 0 ${cx*2} ${cy*2}`)
    svg.innerHTML=`<g fill="none" stroke-linecap="round">
      ${lines.map(({path})=>`<g class="rail">
        <path d="${path}" stroke="#d8e0ec" stroke-width="2" stroke-dasharray="2 7"/>
        <path d="${path}" pathLength="100" stroke-width="2.2" stroke-dasharray="6 6"/>
      </g>`).join('')}</g>
      <g class="base"><use href="#art-folder-back"/></g>
      <g class="packets">${lines.map(()=>`<g class="lane">
        ${['outgoing','outgoing','outgoing','returning','returning'].map((kind,k)=>
          `<g><use href="#art-${kind}" transform="rotate(8)" opacity=".53" x="4" y="-2" ${k===0||k===3?'':'visibility="hidden"'}/>
           <use href="#art-${kind}"/></g>`).join('')}</g>`).join('')}
      </g>
      <g class="bundle"><use href="#art-stack"/></g>
      <g class="cover"><use href="#art-folder-front"/></g>
      ${stages.map(device).join('')}
      <use class="seal" href="#art-ok"/>
      ${glints.map(()=>'<use class="spark" href="#art-star" color="#ffae27"/>').join('')}`
    const one=q=>svg.querySelector(q), all=q=>[...svg.querySelectorAll(q)]
    const base=one('.base'), bundle=one('.bundle'), cover=one('.cover'), seal=one('.seal')
    const sparks=all('.spark'), rails=all('.rail'), lanes=all('.lane')
    const units=all('.unit').map((unit,i)=>{
      const sweep=unit.querySelector('.sweep')
      return {...lines[i],unit,sweep,top:+sweep.dataset.top,height:+sweep.dataset.height,
        tick:unit.querySelector('.tick'),glow:unit.querySelector('.glow'),rail:rails[i].lastElementChild,
        packets:[...lanes[i].children],delay:[.08,.36,.24,.31,.02,.18][i]}
    })
    const size=small?.87:1
    return t=>{
      const angle=2*pi*t/8.4
      const launching=pop(t,.13,.9)-ease(t,2.25,3.75)
      const receiving=ease(t,5.28,6.87)-ease(t,7.73,8.4)
      const sealIn=pop(t,6.67,.83)*(1-ease(t,7.86,8.3))
      const fy=cy+4*Math.cos(angle*2)+4*sealIn
      pose(base,cx,fy,size)
      pose(bundle,cx,fy+4-19*launching-7*receiving,size*(1+.035*launching),
        -4*launching+3*Math.sin(angle*3),size*(.94+.08*launching+.04*receiving))
      const flap=size*(1-.12*launching+.09*sealIn)
      pose(cover,cx,fy+(size-flap)*79,size,0,flap)
      if(alpha(seal,sealIn*2))pose(seal,cx+76*size,fy+54*size,size*1.64*sealIn,18*(1-sealIn))
      sparks.forEach((star,i)=>{
        const [x,y,k]=glints[i]
        const v=.58*launching+sealIn
        if(alpha(star,v))pose(star,cx+x*size,fy+y*size-4*v,k*v,20*Math.sin(angle*4+i))
      })
      for(const {side,row,x,y,delay,point,unit,tick,glow,rail,sweep,top,height,packets} of units){
        const local=t-delay
        const out=ease(local,.36,1.03)-ease(local,3.1,3.84)
        const back=ease(local,4.17,4.6)-ease(local,6.23,6.96)
        if(alpha(rail,(out+back)*.78)){
          set(rail,'stroke',back?'#53cfab':'#ffaf65')
          set(rail,'stroke-dashoffset',((back?1:-1)*local*29%12).toFixed(2))
        }
        for(let j=0;j<packets.length;j++){
          const inbound=j>2
          const f=(local-(inbound?4.3+(j-3)*.54:.34+j*.59))/(inbound?1.84:2.03)
          if(!alpha(packets[j],ease(f,0,.18)-ease(f,.84,1)))continue
          const u=.65*f+.35*ease(f,0,1)
          const [px,py]=point(inbound?1-u:u)
          const r=Math.sin(pi*f)
          const scale=(small?.97:1)*(j===1?.84:1)*(.33+.79*r)
          const tilt=side*(inbound?-1:1)*(12*Math.cos(f*pi)+11*Math.sin(f*5+j))
          pose(packets[j],px,py+Math.sin(2*pi*f+j)*r*7,scale,tilt)
        }
        const work=ease(local,1.72,2.2)-ease(local,4.05,4.55)
        const done=pop(local,3.85,.78)*(1-ease(local,5.27,5.73))
        const bounce=pop(local,1.94,.7)-ease(local,2.17,2.66)
        const k=(small?.865:row?.92:.97)*(1+.074*bounce+.04*done)
        const drift=Math.sin(angle*2+delay*8+row)
        pose(unit,x,y+3.7*drift-5*bounce,k,-side*(row?3:1)+.9*drift)
        alpha(glow,.82*work+.65*done)
        const phase=clamp((local-1.78)/2.15)*2%1
        if(alpha(sweep,work*ease(phase,0,.19)*(1-ease(phase,.91,1)))){
          pose(sweep,0,top+phase*height)
        }
        if(alpha(tick,done*2))pose(tick,side*54,-34,done*.94,-12*(1-done))
      }
    }
  }
  film('network',8.4,1.57,1.74,build)
})()
