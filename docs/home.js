'use strict';
(() => {
  const {film,set,pose,alpha,clamp,ease,pop}=HanMotion
  const pi=Math.PI
  const hues=['#417bea','#0da880','#8b58eb']
  const stroke=(x,y,w,h,color)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(h/2,4)}" fill="${color}"/>`
  const paper=`<g id="page-art">
    <path d="M-98 106V-103Q-98-120-80-120H55L98-77V106Q98 124 80 124H-80Q-98 124-98 106Z" fill="#879cc6" opacity=".2"/>
    <path d="M-98 102V-106Q-98-124-80-124H55L98-81V102Q98 120 80 120H-80Q-98 120-98 102Z" fill="url(#snow)" stroke="#cdd8e9" stroke-width="1.8"/>
    <path d="M55-124 98-81H71Q55-81 55-97Z" fill="url(#pearl)" stroke="#cdd8e9"/>
    <path d="M55-97Q55-81 71-81H97V-75H71Q51-75 55-97" fill="#7183ad" opacity=".14"/>
  </g>`
  function ribbon(color,icon){
    return `<g>
      <path d="M-108-89q0-11 11-11h10v63h-10q-11 0-11-11Z" fill="${color}"/>
      <rect x="-106" y="-93" width="95" height="53" rx="10" fill="${color}" opacity=".3"/>
      <rect x="-108" y="-97" width="95" height="53" rx="10" fill="${color}"/>
      <rect x="-107" y="-96" width="93" height="51" rx="9" fill="url(#shine)" opacity=".32"/>
      <g transform="translate(-60 -71)" fill="white">${icon}</g>
    </g>`
  }
  const graph=[[-62,71,-29,31],[-47,-2,-29,31],[-29,31,-5,79],[-29,31,21,46],[-5,79,21,46],[21,46,4,3],[21,46,65,20],[21,46,57,80],[4,3,65,20]]
  const symbols=[
    '<path d="M-30 13v-26h8l8 11 8-11h7v26h-8V-1l-7 10-8-10v14ZM9-1h7v-12h8v12h7L20 13Z"/>',
    '<path d="M-8-14Q-16-14-16-7T-24 0Q-16 0-16 7T-8 14M8-14Q16-14 16-7T24 0Q16 0 16 7T8 14" stroke="white" fill="none" stroke-width="4.5" stroke-linecap="round"/>',
    '<path d="M-18 6-11-10 5-18 16 1 11 18-10 14Z" opacity=".52"/><path d="M-18 6-11-10 5-18-5 4-10 14ZM5-18 16 1 11 18 4 7Z"/>',
  ]
  // Replace inert marks on the input with lines of type, records and connected notes.
  const md=`<g>
    ${stroke(-70,-17,118,13,'#4368a9')}
    ${[139,106,122].map((w,i)=>stroke(-70,13+i*16,w,7,'#adbfdc')).join('')}
    ${stroke(-70,68,41,26,'#d5e6ff')}<path d="m-68 91 10-12 9 8 6-6 12 10" fill="#77a5ff"/>
    ${stroke(-17,70,86,7,'#73a3f8')}${stroke(-17,85,62,7,'#adc0de')}
  </g>`
  const records=[[[0,33],[42,18]],[[14,28],[51,63]],[[14,43],[67,71]],[[14,26],[48,48]],[[0,41]],[[0,24],[33,22]],[[14,42],[63,58]]]
  const data=records.map((row,i)=>row.map(([x,w],j)=>stroke(x-69,i*16-14,w,8,
    j?(i%2?'#73c4eb':'#f6ab62'):(i===0||i===4||i===5?'#507794':'#52c3a9'))).join('')).join('')
  const notes=`<g stroke="#bdadf8" stroke-linecap="round" stroke-width="3">
    ${graph.map(([x,y,x2,y2])=>`<path pathLength="1" stroke-dasharray="1" d="M${x} ${y}L${x2} ${y2}"/>`).join('')}
    </g>${[[-62,71,8],[-47,-2,7],[-5,79,7],[4,3,10],[65,20,8],[57,80,7],[-29,31,13],[21,46,16]].map(([x,y,r],i)=>
      `<g transform="translate(${x} ${y})"><circle r="${r+5}" fill="#a589ff" opacity=".14"/>
        <circle r="${r}" fill="${i<6?'#a78af6':'#8755ec'}" stroke="white" stroke-width="2.3"/></g>`).join('')}`
  const pdf=`<use href="#page-art"/>${ribbon('#f34b3b','<text text-anchor="middle" y="10" font-family="system-ui" font-size="29" font-weight="800">PDF</text>')}
    ${stroke(-70,-19,99,11,'#4b6183')}
    ${[135,110,80,71,74,57].map((w,i)=>stroke(-70,i*16+6,w,6,'#b7c8e2')).join('')}
    <g fill="none" stroke-width="15" transform="translate(45 66) rotate(-90)">
      <circle r="23" stroke="#86acf9"/><circle r="23" stroke="#ff9852" stroke-dasharray="47 200"/>
    </g>`
  function build(svg,small){
    const [cx,cy,gap]=small?[360,175,225]:[460,171,276]
    const rest=small?.89:.96
    const accents=[[-136,-45],[120,-76],[-113,76],[138,43]]
    set(svg,'viewBox',`0 0 ${cx*2} ${cy*2}`)
    svg.innerHTML=`<defs>${paper}
      <linearGradient id="beam"><stop stop-color="#ff981e" stop-opacity="0"/><stop offset=".2" stop-color="#ff8616"/><stop offset=".8" stop-color="#ff8616"/><stop offset="1" stop-color="#ff981e" stop-opacity="0"/></linearGradient>
      <linearGradient id="beam-halo" x2="0" y2="1"><stop stop-color="#ff8819" stop-opacity="0"/><stop offset="1" stop-color="#ff9b23" stop-opacity=".44"/></linearGradient>
    </defs>
    <ellipse class="ground" rx="158" ry="18" fill="url(#shade)"/>
    <use class="archive" href="#art-folder-back"/>
    ${[0,2,1].map(i=>`<g class="output" data-kind="${i}">
      <ellipse rx="136" ry="16" cy="139" fill="url(#shade)" opacity=".8"/>
      <g class="paper">
        <use href="#page-art"/>
        <g class="ribbon">${ribbon(hues[i],symbols[i])}</g>
        <g class="ink">${[md,data,notes][i]}</g>
        <use class="gleam" href="#art-star" color="${hues[i]}"/>
      </g>
    </g>`).join('')}
    <g class="lid">
      <use href="#art-folder-front"/>
      <g class="download">
        <circle cy="2" r="37" fill="#e44d11" opacity=".4"/>
        <circle r="37" fill="white" stroke="#ff9640" stroke-width="1.3"/>
        <path d="M0-18V7M-12-4 0 8 12-4M-14 17H14" fill="none" stroke="#ed5816" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
    </g>
    ${accents.map(()=>'<use class="flash" href="#art-star" color="#ffaf24"/>').join('')}
    <g class="input">
      <use href="#page-art" transform="translate(-11 3) rotate(-9)"/>
      <use href="#page-art" transform="translate(13 3) rotate(9)"/>
      ${pdf}
      <g class="beam">
        <rect x="-97" y="-36" width="194" height="36" fill="url(#beam-halo)"/>
        <rect x="-152" y="-3" width="304" height="6" rx="3" fill="url(#beam)"/>
        <path d="M-110 0H110" stroke="#fffbe2" stroke-width="2" stroke-linecap="round"/>
        <use href="#art-star" color="#ffb128" x="119"/>
      </g>
    </g>`
    const one=q=>svg.querySelector(q), all=q=>[...svg.querySelectorAll(q)]
    const source=one('.input'), beam=one('.beam'), archive=one('.archive'), down=one('.download')
    const flashes=all('.flash'), lid=one('.lid'), shadow=one('.ground')
    const outputs=all('.output').map(group=>{
      const i=+group.dataset.kind
      return {i,group,page:group.querySelector('.paper'),badge:group.querySelector('.ribbon'),
        star:group.querySelector('.gleam'),ink:group.querySelector('.ink'),
        image:group.querySelector('.ink path[fill]'),
        marks:[...group.querySelectorAll(i===2?'.ink > g[transform]':'.ink rect')],
        edges:[...group.querySelectorAll('.ink path[pathLength]')]}
    })
    return t=>{
      const scan=ease(t,.18,1.83), split=ease(t,1.73,2.44)
      const close=pop(t,5.85,1.21,.88), again=ease(t,8.02,8.8)
      const open=close*(1-ease(again,.28,1))
      const baseY=cy-3
      const start=1-ease(t,1.83,2.15)+ease(again,0,.32)
      pose(shadow,cx,cy+133,.85+.06*start)
      alpha(shadow,start)
      if(alpha(source,start)){
        const k=.99+.028*Math.sin(pi*scan)-.16*(1-start)-.38*open
        pose(source,cx,baseY+4*Math.cos(t/8.8*pi*4)-24*(1-start)-12*open,k,-7*(1-start)+12*open)
        if(alpha(beam,ease(scan,0,.13)-ease(scan,.91,1)))pose(beam,0,-109+scan*216)
      }
      for(const {i,group,page,badge,star,ink,image,marks,edges} of outputs){
        const dir=i-1
        const offset=i*.12
        const unfold=pop(t,1.77+offset*.6,1.62,.94)
        const gather=ease(t,5.69+offset,6.77+offset)
        const spread=unfold*(1-gather)
        const appear=ease(t,1.79,2.03)*(1-ease(again,.22,.87))
        if(!alpha(group,appear))continue
        const lift=18*Math.sin(pi*clamp(unfold))*(Math.abs(dir)||-.67)
        const idle=4.2*Math.sin(t*2.6+i*1.8)*(1-gather)
        const inset=i===1?29:10
        const scale=rest*(1-gather)+.53*gather
        const y=baseY-lift-44*Math.sin(gather*pi)-inset*gather
        pose(group,cx+dir*(gap*spread+44*gather),y,scale)
        alpha(group.firstElementChild,.8*(1-gather)*split)
        pose(page,0,idle,1,dir*((small?2.1:5)*spread+13*gather)+Math.sin(t*2+i)*1.25)
        const icon=pop(t,1.92+offset,.91)
        // Let the tab on the last page peek out when the sheets overlap.
        const tabShift=i===2?gather*78:0
        pose(badge,-50*(1-icon)+tabShift,-64*(1-icon),icon,-10*(1-icon))
        const reveal=ease(t,2.03+offset,3.56+offset)
        alpha(ink,icon)
        if(image)alpha(image,ease(reveal,.54,.81))
        marks.forEach((el,n)=>{
          const f=clamp(reveal*1.8-n/marks.length*.81)
          if(i===2){
            set(el,'opacity',f.toFixed(3))
            const bump=pop(t,3.86+.125*n,.67)-ease(t,4.18+.125*n,4.63+.125*n)
            for(const disk of el.children)pose(disk,0,0,f*(1+.29*bump))
          }else{
            const lit=ease(t,3.9+n*.08,4.24+n*.08)-ease(t,4.52+n*.08,4.98+n*.08)
            pose(el,-70*(1-f),0,f,0,1)
            if(i===1)alpha(el,.75+.25*lit)
          }
        })
        edges.forEach((el,n)=>set(el,'stroke-dashoffset',(1-clamp(reveal*1.7-n*.08)).toFixed(3)))
        const sparkle=(pop(t,3.51+i*.25,.68)-ease(t,3.91+i*.25,4.62+i*.25))
        if(alpha(star,sparkle))pose(star,99,-98,sparkle,-24+sparkle*45)
      }
      alpha(lid,open)
      if(alpha(archive,open)){
        const y=cy+15+65*(1-open)
        const size=1.12*(.75+.25*open)
        pose(archive,cx,y,size)
        pose(lid,cx,y,size)
        const press=pop(t,6.96,.78)*(1-ease(t,7.98,8.39))
        pose(down,68,52+3*Math.cos(t*6),press,12*(1-press))
      }
      flashes.forEach((star,i)=>{
        const [x,y]=accents[i],v=pop(t,6.82+i*.05,.74)*(1-ease(t,7.81,8.4))
        if(alpha(star,v))pose(star,cx+x,cy+y-9*v,(i%2?.86:1.11)*v,43*v)
      })
    }
  }
  film('outputs',8.8,0,4.57,build)
})()
