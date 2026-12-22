/* The home page: the hero's depth, the scroll story, the entrances, the Today deck, the search,
   Lock Screen and recap demos, and pricing. The effects ported from React Bits are in bits.js.
   With reduced motion everything still works, it just doesn't move. */
(function(){
  'use strict';
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var rtl=document.documentElement.dir==='rtl',lang=document.documentElement.lang;
  var clamp=function(v,a,b){return Math.max(a,Math.min(b,v))};
  /* bits.js, GSAP and ScrollTrigger may not have arrived (a dropped request on a poor connection).
     The page then works without the effects: nothing here hides anything that they would show. */
  var noop=function(){};
  var Bits=window.Bits||{on:false,splitText:noop,scrollReveal:noop,scrollVelocity:noop,spotlight:noop,
    countUp:function(el,o){el.textContent=o.format?o.format(o.to):String(Math.round(o.to))}};
  var ST=window.ScrollTrigger,motion=!!(Bits.on&&window.gsap&&ST);
  /* Runs fn at most once a frame while the page scrolls. */
  function onScroll(fn){
    var queued=false;
    addEventListener('scroll',function(){if(!queued){queued=true;requestAnimationFrame(function(){queued=false;fn()})}},{passive:true});
    addEventListener('resize',fn,{passive:true});
    fn();
  }
  /* Calls fn(true/false) as el comes into view and leaves it. */
  function watch(el,fn,margin){
    if(!window.IntersectionObserver){fn(true);return}
    new IntersectionObserver(function(es){es.forEach(function(e){fn(e.isIntersecting)})},{rootMargin:margin||'0px'}).observe(el);
  }
  /* Ties els to the scroll between two points of their own position. render(el, p, i) gets p from
     0 to 1. While an element is still below the screen it is left exactly as the page drew it. */
  function scrub(els,start,end,render){
    if(!motion)return;
    els.forEach(function(el,i){
      var draw=function(self){render(el,self.progress,i)};
      ST.create({trigger:el,start:start,end:end,scrub:true,onUpdate:draw,onRefresh:draw});
    });
  }
  var easeOut=function(t){return 1-Math.pow(1-t,3)};

  /* ---------- Hero ---------- */
  /* The signature moment. As the hero scrolls away, the saves around the phone leave their
     places one after another, curve in and slip behind the phone's glass, as if it had taken
     them in: save anything, and it goes into Revisit. The phone lags behind the scroll and
     grows a little. Everything is tied to the scroll position, so scrolling back up lets them out again. */
  var hero=$('.hero');
  if(hero&&motion){
    var floats=$$('.fl',hero).map(function(el,i){return {el:el,speed:+el.dataset.speed||0,dx:0,dy:0,at:0}}),hp=$('.hs-phone',hero),glow=$('.hero-glow',hero),screen=$('.phone-screen',hp);
    var inOut=function(t){return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2};
    /* Where each save has to travel: from its own centre to a point inside the screen. */
    var measure=function(){
      var keep=hp.style.transform;hp.style.transform='';
      var s=screen.getBoundingClientRect(),cx=s.left+s.width/2,cy=s.top+s.height*.42,shown=[];
      floats.forEach(function(f){
        var was=f.el.style.transform;f.el.style.transform='';
        var r=f.el.getBoundingClientRect();
        f.el.style.transform=was;
        f.on=r.width>0;
        if(f.on){f.dx=cx-(r.left+r.width/2);f.dy=cy-(r.top+r.height/2);shown.push(f)}
      });
      /* The nearest leave first. */
      shown.sort(function(a,b){return Math.abs(a.dy)-Math.abs(b.dy)}).forEach(function(f,i){f.at=.04+i*.07});
      hp.style.transform=keep;
    };
    var draw=function(self){
      var p=self.progress,d=Math.min(innerHeight,900);
      floats.forEach(function(f){
        if(!f.on)return;
        var t=inOut(clamp((p-f.at)/.46,0,1)),drift=f.speed*p*d*.42*(1-t);
        /* A shallow arc on the way in, shrinking to a fifth, gone just as it reaches the glass. */
        var x=f.dx*t,y=f.dy*t+drift-Math.sin(Math.PI*t)*36;
        f.el.style.transform='translate3d('+x.toFixed(1)+'px,'+y.toFixed(1)+'px,0) scale('+(1-.8*t).toFixed(4)+')';
        f.el.style.opacity=t>.8?(1-(t-.8)/.2).toFixed(3):'';
      });
      hp.style.transform='translate3d(0,'+(p*d*.07).toFixed(1)+'px,0) scale('+(1+p*.04).toFixed(4)+')';
      glow.style.transform='translate3d(0,'+(p*d*.22).toFixed(1)+'px,0)';
    };
    ST.create({trigger:hero,start:'top top',end:'bottom top',scrub:true,onUpdate:draw,onRefresh:function(self){measure();draw(self)}});
  }

  /* ---------- Entrances ---------- */
  $$('[data-split]').forEach(function(el){Bits.splitText(el)});
  $$('[data-reveal]').forEach(function(el){Bits.scrollReveal(el)});
  var mq=$('#mq');if(mq)Bits.scrollVelocity(mq);
  Bits.spotlight($$('[data-spot]'));
  /* Cards rise into place as they enter. In a row, each starts a beat after the one before. */
  if(motion){
    var rise=function(el,p,i){
      var t=easeOut(clamp(p*1.25-(i%3)*.12,0,1));
      el.style.transform=p<=0||t>=1?'':'translate3d(0,'+((1-t)*56).toFixed(1)+'px,0) scale('+(.965+.035*t).toFixed(4)+')';
    };
    var wide=matchMedia('(min-width:700px)').matches;
    ['.bento-main>.bc','.bento-more','.tiles','.tools','.plans'].forEach(function(sel){
      var els=$$(sel);
      /* Rows that swipe sideways on a phone move as one; elsewhere each card moves on its own. */
      if(wide&&els.length===1&&els[0].classList.contains('snap'))els=$$(sel+'>*');
      scrub(els,'top bottom','clamp(top 72%)',rise);
    });
    scrub($$('.lockdemo, .deck-wrap, .credit-box, .faq-list'),'top bottom','clamp(top 72%)',rise);
    /* The devices come together as the lineup rises into view. */
    var lineup=$('#lineup');
    if(lineup){
      var mac=$('.mac',lineup),ipad=$('.lu-ipad',lineup),phone=$('.lu-phone',lineup),sx=rtl?-1:1;
      scrub([lineup],'top bottom','clamp(center 58%)',function(el,p){
        var t=easeOut(p),q=1-t;
        if(p<=0){mac.style.transform=ipad.style.transform=phone.style.transform='';return}
        mac.style.transform='translate3d(0,'+(q*8)+'%,0) scale('+(.9+.1*t)+')';
        ipad.style.transform='translate3d('+(-sx*q*34)+'%,'+(q*14)+'%,0)';
        phone.style.transform='translate3d('+(sx*q*90)+'%,'+(q*18)+'%,0)';
      });
    }
    /* The two real recap screens fan out from behind the player. */
    var sides=$$('.rc-side');
    scrub($$('.recap-demo'),'top bottom','clamp(center 55%)',function(el,p){
      var t=easeOut(p);
      sides.forEach(function(s,i){
        var dir=(i?1:-1)*sx2();
        s.style.transform=p<=0?'':'translate3d('+(-dir*(1-t)*46)+'%,'+((1-t)*6)+'%,0) rotate('+(dir*7*t)+'deg)';
      });
    });
  }
  function sx2(){return rtl?-1:1}

  /* ---------- The story ---------- */
  /* The track is a few screens tall and the phone stays pinned in it. How far you've scrolled
     through it picks the step; the phone shows that step's real screen, and the bar under it
     fills. On a very short screen nothing is pinned and every step is simply listed. */
  var track=$('#story');
  if(track){
    var sphone=$('.story-phone',track),ssteps=$$('.ss',track),sbar=$('.story-bar',track),scur=-1,tall=matchMedia('(min-height:560px)');
    var story=track.closest('.story'),after=story.nextElementSibling,pin=$('.story-pin',track),slist=$('.story-steps',track);
    /* The stylesheet pins the story only under .live, which is set here, by the script that drives
       it. If the page was already scrolled past the story (a link to a later section), the extra
       height is taken out of the scroll position so what the visitor is looking at stays put. */
    var was=after?after.getBoundingClientRect().top:0,past=track.getBoundingClientRect().bottom<0;
    story.classList.add('live');
    /* The spare room under the last caption on a phone; the Today panel moves up into it. */
    var tail=function(){
      if(!after)return;
      var gap=0;
      if(tall.matches&&matchMedia('(max-width:899px)').matches&&getComputedStyle(pin).position==='sticky')
        gap=pin.getBoundingClientRect().bottom-(slist.getBoundingClientRect().top+ssteps[ssteps.length-1].offsetHeight);
      after.style.setProperty('--tail',clamp(Math.round(gap),0,400)+'px');
    };
    tail();
    addEventListener('resize',tail,{passive:true});
    addEventListener('load',tail);
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(tail);
    if(after&&past){var moved=after.getBoundingClientRect().top-was;if(moved)scrollBy(0,moved)}
    var supd=function(){
      var r=track.getBoundingClientRect(),span=r.height-innerHeight;
      if(!tall.matches||span<=0){
        if(scur!==-2){scur=-2;sphone.dataset.s=3;ssteps.forEach(function(el){el.classList.add('on')})}
        return;
      }
      var p=clamp(-r.top/span,0,.9999)*4,s=Math.floor(p);
      sbar.style.setProperty('--p',p.toFixed(3));
      if(s===scur)return;
      scur=s;sphone.dataset.s=s;
      ssteps.forEach(function(el,i){el.classList.toggle('on',i===s)});
    };
    onScroll(supd);
    if(tall.addEventListener)tall.addEventListener('change',supd);
  }

  /* ---------- Today deck ---------- */
  /* Works like the app's Today: swipe right to keep, left to let go (mirrored for right-to-left
     languages), or use the buttons. The card follows your finger, tilts up to 12°, flies off
     with the speed you threw it at, or springs back. */
  var deck=$('#deck');
  if(deck){
    var cards=$$('.dcard',deck),dashes=$$('.dashes i',deck),count=$('.deck-count',deck),toast=$('.deck-toast',deck);
    var done=$('.deck-done',deck),acts=$$('.deck-acts button',deck),idle=count.textContent;
    var at=0,busy=false,anim=0;
    var keepLabel=$('[data-act=keep] span',deck).textContent,letLabel=$('[data-act=letgo] span',deck).textContent;

    cards.forEach(function(c){
      c.insertAdjacentHTML('beforeend','<span class="stamp k" aria-hidden="true"></span><span class="stamp l" aria-hidden="true"></span>');
      $('.stamp.k',c).textContent=keepLabel;$('.stamp.l',c).textContent=letLabel;
    });

    function layout(){
      cards.forEach(function(c,i){
        c.classList.toggle('top',i===at);c.classList.toggle('next',i===at+1);c.classList.toggle('later',i>=at+2);
        if(i<at)c.classList.add('gone');
        var hide=i!==at;c.setAttribute('aria-hidden',String(hide));c.inert=hide;
      });
      dashes.forEach(function(d,i){d.classList.toggle('on',i<at)});
      var left=cards.length-at;
      count.textContent=at===0?idle:deck.dataset.left.replace('{n}',left);
      var finished=at>=cards.length;
      done.hidden=!finished;done.classList.toggle('show',finished);
      acts.forEach(function(b){b.disabled=finished});
    }
    function say(text){
      toast.textContent='';
      var s=document.createElement('span');s.textContent=text;toast.appendChild(s);
      clearTimeout(say.t);say.t=setTimeout(function(){toast.textContent=''},2600);
    }
    function place(c,x,y){c.style.transform='translate3d('+x+'px,'+y+'px,0) rotate('+clamp(x/30,-12,12)+'deg)'}
    /* The card underneath rises to meet you as the top one moves away. */
    function follow(p){
      var n=cards[at+1];if(!n)return;
      if(p===null){n.style.transition='';n.style.transform='';return}
      n.style.transition='none';n.style.transform='translateY('+(10-10*p)+'px) scale('+(.96+.04*p)+')';
    }
    function stamps(c,dx){
      var p=Math.min(Math.abs(dx)/90,1),keep=rtl?dx<0:dx>0;
      $('.stamp.k',c).style.opacity=keep?p:0;$('.stamp.l',c).style.opacity=keep?0:p;
    }
    /* Buttons send the card off the way the app does: sideways for keep and let go, down for
       snooze, up for do it. A thrown card is already gone, so it just gets put away. */
    var AWAY={keep:'translateX(120%) rotate(8deg)',letgo:'translateX(-120%) rotate(-8deg)',snooze:'translateY(60px) scale(.9)',do:'translateY(-40px) scale(1.03)'};
    function act(kind,thrown){
      if(busy||at>=cards.length)return;
      var c=cards[at];
      busy=true;cancelAnimationFrame(anim);
      if(!thrown){
        var away=AWAY[kind];
        if(rtl&&(kind==='keep'||kind==='letgo'))away=AWAY[kind==='keep'?'letgo':'keep'];
        c.classList.remove('drag');c.style.transform=away;
      }
      c.classList.add('gone');
      say(kind==='keep'?c.dataset.keep:deck.dataset[kind==='letgo'?'letgo':kind==='snooze'?'snoozed':'done']);
      follow(null);at++;
      setTimeout(function(){layout();busy=false;if(at>=cards.length)done.focus()},reduced||thrown?0:260);
    }
    function reset(){
      at=0;
      cards.forEach(function(c){c.classList.remove('gone','drag');c.style.transform='';c.style.transition='';stamps(c,0)});
      toast.textContent='';layout();
      var b=$('[data-act=do]',deck);if(b)b.focus();
    }
    done.tabIndex=-1;
    acts.forEach(function(b){b.addEventListener('click',function(){act(b.dataset.act)})});
    $('.deck-again',deck).addEventListener('click',reset);

    /* A thrown card keeps its speed (at least 1.4 px/ms) until it's off the deck. */
    function fly(c,x,y,v){
      var dir=x>0?1:-1,speed=Math.max(Math.abs(v),1.4)*dir,last=performance.now(),w=deck.offsetWidth;
      stamps(c,dir*90);follow(1);
      (function step(t){
        var dt=Math.min(32,t-last);last=t;x+=speed*dt;y+=speed*dt*.08;place(c,x,y);
        if(Math.abs(x)<w*1.3)anim=requestAnimationFrame(step);
        else act((dir>0)!==rtl?'keep':'letgo',true);
      })(last);
    }
    /* A card that didn't go far enough springs back, like the app's (response .35, damping .7). */
    function springBack(c,x,y,v){
      var k=320,d=2*.7*Math.sqrt(k),vx=v*1000,vy=0,last=performance.now();
      (function step(t){
        var dt=Math.min(.032,(t-last)/1000);last=t;
        vx+=(-k*x-d*vx)*dt;x+=vx*dt;vy+=(-k*y-d*vy)*dt;y+=vy*dt;
        if(Math.abs(x)<.5&&Math.abs(vx)<8&&Math.abs(y)<.5){c.style.transform='';c.classList.remove('drag');stamps(c,0);follow(null);return}
        place(c,x,y);stamps(c,x);follow(Math.min(1,Math.abs(x)/110));
        anim=requestAnimationFrame(step);
      })(last);
    }
    /* Dragging: only sideways moves count, so the page still scrolls on a phone. */
    var drag=null;
    deck.addEventListener('pointerdown',function(e){
      var c=e.target.closest('.dcard.top');
      if(!c||busy||e.button>0)return;
      cancelAnimationFrame(anim);
      drag={c:c,x0:e.clientX,y0:e.clientY,x:0,y:0,on:null,id:e.pointerId,hist:[[e.timeStamp,e.clientX]]};
    });
    deck.addEventListener('pointermove',function(e){
      if(!drag||e.pointerId!==drag.id)return;
      var dx=e.clientX-drag.x0,dy=e.clientY-drag.y0;
      if(drag.on===null){
        if(Math.abs(dx)<8&&Math.abs(dy)<8)return;
        drag.on=Math.abs(dx)>Math.abs(dy)*1.2;
        if(!drag.on){drag=null;return}
        drag.c.setPointerCapture(e.pointerId);drag.c.classList.add('drag');
      }
      drag.x=dx;drag.y=dy*.2;
      drag.hist.push([e.timeStamp,e.clientX]);if(drag.hist.length>6)drag.hist.shift();
      place(drag.c,drag.x,drag.y);stamps(drag.c,dx);follow(Math.min(1,Math.abs(dx)/110));
    });
    function end(e){
      if(!drag||e.pointerId!==drag.id)return;
      var d=drag;drag=null;
      if(!d.on)return;
      var h=d.hist,first=h[0],lastS=h[h.length-1];
      for(var i=h.length-1;i>=0&&lastS[0]-h[i][0]<100;i--)first=h[i];
      var v=(lastS[1]-first[1])/Math.max(16,lastS[0]-first[0]);
      var th=Math.min(110,deck.offsetWidth*.28);
      var go=Math.abs(d.x)>th||(Math.abs(v)>.5&&Math.abs(d.x)>30&&(v>0)===(d.x>0));
      if(reduced){
        d.c.classList.remove('drag');
        if(go)act((d.x>0)!==rtl?'keep':'letgo');else{d.c.style.transform='';follow(null)}
        stamps(d.c,0);return;
      }
      if(go)fly(d.c,d.x,d.y,v);else springBack(d.c,d.x,d.y,v);
    }
    deck.addEventListener('pointerup',end);
    deck.addEventListener('pointercancel',end);
    layout();
  }

  /* ---------- Search demo ---------- */
  /* The same idea as the app's search, in miniature: a save's own words make it a best match,
     related words make it close in meaning. Mirrors sd_match in tools/build.py. */
  var sd=$('#sdemo');
  if(sd){
    var sq=$('input',sd),chips=$$('.sd-chip',sd),words=JSON.parse(sd.dataset.words),items=[];
    $$('.sd-item',sd).forEach(function(li){items[+li.dataset.i]=li});
    var bestL=$('.sd-best',sd),closeL=$('.sd-close',sd),hb=$('.sd-hb',sd),hc=$('.sd-hc',sd),none=$('.sd-none',sd);
    var hit=function(ws,q,toks){return ws.toLowerCase().split(/\s+/).some(function(w){return w&&(q.indexOf(w)>-1||toks.some(function(t){return w.indexOf(t)===0}))})};
    function run(raw,fresh){
      var q=raw.toLowerCase().trim(),toks=q.split(/[\s,.;:!?¿¡、。，]+/).filter(function(t){return t.length>=3});
      var best=[],close=[];
      if(q)words.forEach(function(w,i){if(hit(w[0],q,toks))best.push(i);else if(hit(w[1],q,toks))close.push(i)});
      items.forEach(function(li){li.hidden=true;li.classList.remove('new')});
      var k=0;
      function put(list,el){return function(i){var li=items[i];el.appendChild(li);li.hidden=false;if(fresh){li.style.setProperty('--k',k++);li.classList.add('new')}}}
      best.forEach(put(best,bestL));close.forEach(put(close,closeL));
      hb.hidden=!best.length;hc.hidden=!close.length;none.hidden=!!(best.length||close.length);
      chips.forEach(function(c){c.setAttribute('aria-pressed',String(c.textContent.toLowerCase()===q))});
    }
    var typing=0;
    /* Types a query into the box, a letter at a time, then searches. */
    function type(text){
      clearInterval(typing);
      if(reduced){sq.value=text;run(text,false);return}
      var i=0;sq.value='';
      typing=setInterval(function(){
        sq.value=text.slice(0,++i);
        if(i>=text.length){clearInterval(typing);run(text,true)}
      },45);
    }
    chips.forEach(function(c){c.addEventListener('click',function(){type(c.textContent)})});
    var deb=0;
    sq.addEventListener('input',function(){clearInterval(typing);clearTimeout(deb);deb=setTimeout(function(){run(sq.value,true)},120)});
    var typed=false;
    watch(sd,function(on){if(on&&!typed){typed=true;type(chips[0].textContent)}},'0px 0px -30% 0px');
  }

  /* ---------- Lock Screen and Dynamic Island ---------- */
  /* The Live Activity's buttons work, and the island opens when you tap it. Both show the same
     three cards as the deck. The clock shows your time. */
  var ld=$('#lockdemo');
  if(ld){
    var lcards=JSON.parse(ld.dataset.cards),ln=0,island=$('.island',ld),tog=$('.is-toggle',ld),isx=$('.is-x',ld);
    var lcard=$('.la-card',ld),ldone=$('.la-done',ld),lstat=$('[role=status]',ld);
    function lrender(){
      var fin=ln>=lcards.length;
      ld.dataset.n=ln;island.dataset.n=ln;
      $$('.ring',ld).forEach(function(r){r.style.setProperty('--p',(ln/lcards.length).toFixed(3))});
      if(!fin){$$('.la-title',ld).forEach(function(t){t.textContent=lcards[ln].t});$$('.why-t',ld).forEach(function(w){w.textContent=lcards[ln].w})}
      lcard.hidden=fin;ldone.hidden=!fin;
      if(fin)setIsland(false);
    }
    function setIsland(open){
      tog.setAttribute('aria-expanded',String(open));
      if(open){isx.hidden=false;requestAnimationFrame(function(){island.classList.add('open')})}
      else{island.classList.remove('open');setTimeout(function(){if(!island.classList.contains('open'))isx.hidden=true},reduced?0:300)}
    }
    function lact(a){
      if(ln>=lcards.length)return;
      lstat.textContent=a==='keep'?lcards[ln].k:ld.dataset[a==='letgo'?'letgo':'snoozed'];
      if(!reduced){lcard.classList.remove('out');void lcard.offsetWidth;lcard.classList.add('out')}
      setTimeout(function(){ln++;lrender()},reduced?0:160);
    }
    $$('.la-b',ld).forEach(function(b){b.addEventListener('click',function(){lact(b.dataset.a);if(b.closest('.is-x'))setIsland(false)})});
    tog.addEventListener('click',function(){if(ln<lcards.length)setIsland(tog.getAttribute('aria-expanded')!=='true')});
    $('.la-again',ld).addEventListener('click',function(){ln=0;lrender();$('.la-card .la-b',ld).focus()});
    document.addEventListener('click',function(e){if(island.classList.contains('open')&&!e.target.closest('.island'))setIsland(false)});
    ld.addEventListener('keydown',function(e){if(e.key==='Escape'&&island.classList.contains('open')){setIsland(false);tog.focus()}});
    /* Your own time and date, in this page's language, the way a Lock Screen shows them. */
    var tEl=$('[data-time]',ld),dEl=$('[data-date]',ld);
    function tick(){
      try{
        var now=new Date(),loc=lang+'-u-nu-latn';
        tEl.textContent=new Intl.DateTimeFormat(loc,{hour:'numeric',minute:'2-digit'}).formatToParts(now).filter(function(p){return p.type!=='dayPeriod'}).map(function(p){return p.value}).join('').trim();
        dEl.textContent=new Intl.DateTimeFormat(loc,{weekday:'long',month:'long',day:'numeric'}).format(now);
      }catch(err){}
    }
    tick();setInterval(tick,20000);
    lrender();
  }

  /* ---------- Weekly recap ---------- */
  /* Five screens that play like the app's recap. Tap the right side for the next one, the left
     for the one before. It only plays while it's on screen, and Pause stops it. */
  var rd=$('#recap-demo');
  if(rd){
    var pages=$$('.rc-page',rd),rbars=$$('.rc-bars i',rd),pb=$('.rc-pause',rd),pi=0,rtimer=0,paused=reduced,seen=false,DUR=4800;
    function hold(){rd.classList.toggle('paused',paused||!seen)}
    function schedule(){clearTimeout(rtimer);if(!paused&&seen)rtimer=setTimeout(function(){show(pi+1)},DUR)}
    function countUp(){
      $$('.num',pages[0]).forEach(function(n){Bits.countUp(n,{from:0,to:+n.dataset.n,duration:1.4})});
    }
    function show(i){
      pi=(i+pages.length)%pages.length;
      pages.forEach(function(p,k){p.classList.toggle('on',k===pi)});
      rbars.forEach(function(b,k){b.classList.toggle('done',k<pi);b.classList.remove('cur')});
      void rbars[pi].offsetWidth;rbars[pi].classList.add('cur');
      rd.style.setProperty('--dur',DUR+'ms');
      if(pi===0)countUp();
      schedule();
    }
    $('.rc-next',rd).addEventListener('click',function(){show(pi+1)});
    $('.rc-prev',rd).addEventListener('click',function(){show(pi-1)});
    function setPaused(p){
      paused=p;
      $('.rp-l',pb).textContent=pb.dataset[p?'play':'pause'];
      $('.rp-i',pb).innerHTML=p?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 5v14l11-7Z" fill="currentColor"/></svg>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 5.5v13M15.5 5.5v13" stroke-width="2.6"/></svg>';
      hold();if(p)clearTimeout(rtimer);else show(pi);
    }
    pb.addEventListener('click',function(){setPaused(!paused)});
    watch(rd,function(on){seen=on;hold();if(on&&!paused)show(pi);else clearTimeout(rtimer)});
    if(reduced)setPaused(true);
    show(0);
  }

  /* ---------- Pricing ---------- */
  var bill=$$('[data-bill]');
  bill.forEach(function(b){
    b.addEventListener('click',function(){
      var k=b.dataset.bill;
      bill.forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});
      $$('.plans [data-y]').forEach(function(el){
        el.textContent=el.getAttribute('data-'+k);
        el.classList.remove('swap');void el.offsetWidth;el.classList.add('swap');
      });
    });
  });

  /* The estimator adds up a month of credits and names the plan that covers it. The meter is on
     a log scale so 10, 300 and 1,500 all fit. */
  var est=$('#est');
  if(est){
    var ranges=$$('input[type=range]',est),etot=$('.est-total span',est),efit=$('.est-fit',est),ebar=$('.meter i',est);
    var fmt=function(n){var s=String(n);return est.dataset.group==='0'&&n<10000?s:s.replace(/\B(?=(\d{3})+(?!\d))/g,est.dataset.sep)};
    function eupd(){
      var t=0;
      ranges.forEach(function(r){
        var v=+r.value,txt=est.dataset.count.replace('{n}',fmt(v));
        t+=v*(+r.dataset.cost);r.nextElementSibling.textContent=txt;r.setAttribute('aria-valuetext',txt);
      });
      var was=+etot.dataset.total;etot.dataset.total=t;
      Bits.countUp(etot,{from:was,to:t,duration:.45,format:function(n){return est.dataset.total.replace('{n}',fmt(Math.round(n)))}});
      var f=est.dataset[t<=10?'free':t<=300?'plus':t<=1500?'pro':'more'];
      if(efit.textContent!==f)efit.textContent=f;
      ebar.style.setProperty('--at',(Math.log(t+1)/Math.log(3001)).toFixed(4));
    }
    ranges.forEach(function(r){r.addEventListener('input',eupd)});
    eupd();
  }
})();
