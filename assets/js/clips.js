/* Screen recordings inside the device frames. A clip sits over its screenshot and is only
   fetched when it is about to play. It plays muted and inline while its frame is on screen
   and its step is the one showing, and stops when it scrolls away or the tab is hidden.
   With reduced motion or Save-Data nothing plays by itself: the screenshot stays and the
   button offers Play. Without this script the screenshots are simply screenshots. */
(function(){
  'use strict';
  var vids=[].slice.call(document.querySelectorAll('video[data-clip]'));
  if(!vids.length||!('IntersectionObserver' in window)||!('MutationObserver' in window))return;
  var reduce=matchMedia('(prefers-reduced-motion: reduce)'),conn=navigator.connection||{};
  var still=function(){return reduce.matches||conn.saveData===true};
  var paused=false,asked=false;      /* the visitor pressed Pause / pressed Play */
  var buttons=[].slice.call(document.querySelectorAll('.clip-btn'));

  var load=function(v){
    if(v.dataset.loaded)return;
    v.dataset.loaded='1';
    [].forEach.call(v.querySelectorAll('source[data-src]'),function(s){s.src=s.getAttribute('data-src')});
    v.load();
  };
  /* A clip inside the scroll story belongs to one step; it is "showing" when the phone is on that step. */
  var showing=function(v){
    var shot=v.closest('.sshot'),phone=v.closest('.story-phone');
    if(!shot||!phone)return true;
    return shot.classList.contains('ss-'+phone.dataset.s);
  };
  var wants=function(){return !paused&&(!still()||asked)};
  var paint=function(){
    var on=wants();
    buttons.forEach(function(b){
      /* The button shows only while its frame is on a step that has a clip. */
      b.hidden=!vids.some(function(v){return v.closest('.phone')===b.parentElement&&showing(v)});
      b.classList.toggle('is-paused',!on);
      b.setAttribute('aria-label',on?b.dataset.pause:b.dataset.play);
    });
  };
  var update=function(v){
    var go=v._seen&&showing(v)&&!document.hidden&&wants();
    if(go){
      load(v);
      v.loop=!still()&&!v.hasAttribute('data-once');
      var p=v.play();
      /* The browser may refuse to play by itself (Low Power Mode, a strict autoplay setting).
         Then the screenshot stays and the button offers Play; a tap is allowed to start it. */
      if(p&&p.catch)p.catch(function(e){if(e&&e.name==='NotAllowedError'&&!paused){paused=true;paint()}});
    }else{
      clearTimeout(v._again);
      if(!v.paused)v.pause();
      /* Leaving a step puts its clip back to the start, so it begins again next time. */
      if(!showing(v)&&v.dataset.loaded){v.classList.remove('on');try{v.currentTime=0}catch(e){}}
    }
  };
  var all=function(){vids.forEach(update);paint()};

  var io=new IntersectionObserver(function(es){
    es.forEach(function(e){e.target._seen=e.isIntersecting&&e.intersectionRatio>=.4;update(e.target)});
  },{threshold:[0,.4,.8]});
  vids.forEach(function(v){
    io.observe(v);
    v.addEventListener('playing',function(){v.classList.add('on')});
    /* Played once under reduced motion: go back to the screenshot and offer Play again. */
    v.addEventListener('ended',function(){
      if(still()){asked=false;v.classList.remove('on');paint();return}
      /* A clip whose end doesn't match its start: hold the last frame, fade back to the
         screenshot (which is its first frame), then play again. */
      clearTimeout(v._again);
      v._again=setTimeout(function(){
        v.classList.remove('on');
        v._again=setTimeout(function(){try{v.currentTime=0}catch(e){}update(v)},700);
      },1300);
    });
    v.addEventListener('error',function(){v.classList.remove('on')},true);
    var phone=v.closest('.story-phone');
    if(phone&&!phone._clips){phone._clips=1;new MutationObserver(all).observe(phone,{attributes:true,attributeFilter:['data-s']})}
  });
  buttons.forEach(function(b){
    b.addEventListener('click',function(){
      if(wants()){paused=true;asked=false}else{paused=false;asked=true}
      all();
    });
  });
  document.addEventListener('visibilitychange',all);
  if(reduce.addEventListener)reduce.addEventListener('change',all);
  paint();
})();
