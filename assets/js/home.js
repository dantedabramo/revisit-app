/* The home page: the Today deck you can play with, and the yearly/monthly price switch. */
(function(){
  'use strict';
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Today deck ---------- */
  /* Works like the app's Today: swipe right to keep, left to let go (mirrored for right-to-left
     languages), or use the buttons. When the cards are done, so are you. */
  var deck=$('#deck');
  if(deck){
    var cards=$$('.dcard',deck),dashes=$$('.dashes i',deck),count=$('.deck-count',deck),toast=$('.deck-toast',deck);
    var done=$('.deck-done',deck),acts=$$('.deck-acts button',deck),idle=count.textContent;
    var rtl=document.documentElement.dir==='rtl',at=0,busy=false;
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
    /* Each action sends the card off the way the app does: sideways for keep and let go, down
       for snooze, up for do it. */
    var AWAY={keep:'translateX(120%) rotate(8deg)',letgo:'translateX(-120%) rotate(-8deg)',snooze:'translateY(60px) scale(.9)',do:'translateY(-40px) scale(1.03)'};
    function act(kind){
      if(busy||at>=cards.length)return;
      var c=cards[at];
      busy=true;
      var away=AWAY[kind];
      if(rtl&&(kind==='keep'||kind==='letgo'))away=AWAY[kind==='keep'?'letgo':'keep'];
      c.classList.remove('drag');
      c.style.transform=away;
      c.classList.add('gone');
      say(kind==='keep'?c.dataset.keep:deck.dataset[kind==='letgo'?'letgo':kind==='snooze'?'snoozed':'done']);
      at++;
      setTimeout(function(){layout();busy=false;if(at>=cards.length)done.focus()},reduced?0:260);
    }
    function reset(){
      at=0;
      cards.forEach(function(c){c.classList.remove('gone');c.style.transform='';stamps(c,0)});
      toast.textContent='';layout();
      var b=$('[data-act=do]',deck);if(b)b.focus();
    }
    done.tabIndex=-1;
    acts.forEach(function(b){b.addEventListener('click',function(){act(b.dataset.act)})});
    $('.deck-again',deck).addEventListener('click',reset);

    function stamps(c,dx){
      var p=Math.min(Math.abs(dx)/90,1),keep=rtl?dx<0:dx>0;
      $('.stamp.k',c).style.opacity=keep?p:0;$('.stamp.l',c).style.opacity=keep?0:p;
    }
    /* Dragging: only sideways moves count, so the page still scrolls on a phone. */
    var drag=null;
    deck.addEventListener('pointerdown',function(e){
      var c=e.target.closest('.dcard.top');
      if(!c||busy||e.button>0)return;
      drag={c:c,x:e.clientX,y:e.clientY,dx:0,on:null,id:e.pointerId,t:Date.now()};
    });
    deck.addEventListener('pointermove',function(e){
      if(!drag||e.pointerId!==drag.id)return;
      var dx=e.clientX-drag.x,dy=e.clientY-drag.y;
      if(drag.on===null){
        if(Math.abs(dx)<8&&Math.abs(dy)<8)return;
        drag.on=Math.abs(dx)>Math.abs(dy)*1.2;
        if(!drag.on){drag=null;return}
        drag.c.setPointerCapture(e.pointerId);drag.c.classList.add('drag');
      }
      drag.dx=dx;
      drag.c.style.transform='translateX('+dx+'px) rotate('+Math.max(-12,Math.min(12,dx/30))+'deg)';
      stamps(drag.c,dx);
    });
    function end(e){
      if(!drag||e.pointerId!==drag.id)return;
      var d=drag;drag=null;
      if(!d.on)return;
      d.c.classList.remove('drag');
      var v=d.dx/Math.max(1,Date.now()-d.t);
      if(Math.abs(d.dx)>90||Math.abs(v)>.6&&Math.abs(d.dx)>30){
        var right=d.dx>0;act((right!==rtl)?'keep':'letgo');stamps(d.c,0);
      }else{d.c.style.transform='';stamps(d.c,0)}
    }
    deck.addEventListener('pointerup',end);
    deck.addEventListener('pointercancel',end);
    layout();
  }

  /* ---------- Pricing ---------- */
  var bill=$$('[data-bill]');
  bill.forEach(function(b){
    b.addEventListener('click',function(){
      var k=b.dataset.bill;
      bill.forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});
      $$('.plans [data-y]').forEach(function(el){el.textContent=el.getAttribute('data-'+k)});
    });
  });
})();
