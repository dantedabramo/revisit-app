/* Support, privacy and terms: jumping to a section also moves keyboard focus there, and marks it
   for a moment so it's easy to spot. */
(function(){
  'use strict';
  function mark(id){
    var el=id&&document.getElementById(id);
    if(!el)return;
    var h=el.querySelector('h2')||el;
    h.tabIndex=-1;h.focus({preventScroll:true});
    el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest('.toc a, .jump a');
    if(a)setTimeout(function(){mark(a.hash.slice(1))},0);
  });
  if(location.hash)mark(location.hash.slice(1));
})();
