const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
function animate(element, frames, duration = 260) {
  if (!reduced.matches) element.animate(frames, {duration, easing:'cubic-bezier(.18,.78,.26,1)'});
}

$('.follow').append($('.github').cloneNode(true));
for (const modal of $$('dialog')) {
  modal.insertAdjacentHTML('afterbegin','<button class="close" aria-label="Close" autofocus><s>close</s></button>');
  modal.querySelector('.close').onclick = () => modal.close();
  modal.onclick = event => {
    const r = modal.getBoundingClientRect();
    if (event.target === modal && (event.clientX < r.left || event.clientX > r.right ||
      event.clientY < r.top || event.clientY > r.bottom)) modal.close();
  };
}
for (const el of $$('s')) {
  el.innerHTML = '<img src="art/' + el.textContent + '.svg" alt="" width="20" height="20">';
}
for (const el of $$('i')) {
  el.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><use href="#'+el.textContent+'"/></svg>';
}
function showModal(id) {
  $('dialog[open]')?.close();
  const dialog = $('#'+id);
  dialog.showModal();
  dialog.scrollTop = 0;
  animate(dialog,[{opacity:.3,transform:'translateY(10px) scale(.98)'},{opacity:1,transform:'none'}]);
}
for (const el of $$('[data-open]')) el.onclick = () => showModal(el.dataset.open);

async function stars() {
  const {repository, stars} = window.TERN || {};
  let value = stars;
  const key = 'tern-stars-' + repository;
  if (value === null) {
    let cached;
    try { cached = JSON.parse(localStorage.getItem(key)); } catch {}
    value = cached?.value;
    if (!cached || Date.now()-cached.time > 3600000) {
      try {
        const response = await fetch('https://api.github.com/repos/'+repository, {signal:AbortSignal.timeout(4500)});
        if (response.ok) {
          value = (await response.json()).stargazers_count;
          localStorage.setItem(key,JSON.stringify({time:Date.now(),value}));
        }
      } catch { /* Offline and rate-limited visitors retain the last successful count. */ }
    }
  }
  if (!Number.isSafeInteger(value) || value<0) {
    for (const badge of $$('.count')) badge.remove();
    return;
  }
  for (const counter of $$('.stars')) {
    counter.textContent = value.toLocaleString('en-US');
    counter.setAttribute('aria-label',counter.textContent+' stars');
    animate(counter,[{opacity:0,transform:'translateY(4px)'},{opacity:1,transform:'none'}]);
  }
}
stars();

const toggle = $('#toggle');
function menu(open) {
  toggle.setAttribute('aria-expanded',open);
  if (open) animate($('#links'),[{opacity:0,transform:'translateY(-5px)'},{opacity:1,transform:'none'}]);
}
toggle.onclick = () => menu(toggle.getAttribute('aria-expanded') !== 'true');
document.addEventListener('click',event => { if (!toggle.contains(event.target)) menu(false); });
document.addEventListener('keydown',event => {
  if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
    menu(false);
    toggle.focus();
  }
});
$('header').addEventListener('focusout',e => { if (!$('header').contains(e.relatedTarget)) menu(false); });

const captions = [
  'Jump between pages or search the whole document as you type.',
  'Select a sentence to bring highlights and notes right to your fingertips.',
  'Drag a thumbnail to move a page. Save a copy to keep the original intact.'
];
const scenes = $$('.scenes button');
function slide() {
  const active = $('.scenes [aria-pressed=true]');
  const pill = $('.scenes span');
  pill.style.width = active.offsetWidth+'px';
  pill.style.transform = 'translateX('+active.offsetLeft+'px)';
}
scenes.forEach((button,index) => {
  button.onclick = () => {
    if (button.getAttribute('aria-pressed') === 'true') return;
    scenes.forEach(b => b.setAttribute('aria-pressed', b===button));
    $('.frame').dataset.scene = index;
    $('.pg').textContent = index ? 2 : 1;
    $('#caption').textContent = captions[index];
    animate($('#caption'),[{opacity:.25,transform:'translateY(4px)'},{opacity:1,transform:'none'}]);
    slide();
  };
  button.onkeydown = e => {
    if (!['ArrowLeft','ArrowRight'].includes(e.key)) return;
    const next = scenes[(index+(e.key==='ArrowRight'?1:-1)+scenes.length)%scenes.length];
    next.focus();
    next.click();
  };
});
new ResizeObserver(slide).observe($('.scenes'));
slide();
$('.theme').onclick = () => $('.theme').setAttribute('aria-pressed',$('.window').classList.toggle('dark'));

for (const d of $$('details')) {
  const title = d.querySelector('summary');
  title.onclick = event => {
    if (reduced.matches) return;
    event.preventDefault();
    const open = d.dataset.open !== undefined ? d.dataset.open === 'true' : d.open;
    const from = d.getBoundingClientRect().height;
    d.getAnimations().forEach(a=>a.cancel());
    d.dataset.open = String(!open);
    d.open = true;
    const to = open ? title.offsetHeight : d.offsetHeight;
    d.style.overflow = 'hidden';
    const effect = d.animate([{height:from+'px'},{height:to+'px'}],{duration:245,easing:'cubic-bezier(.2,.8,.2,1)'});
    effect.onfinish = () => { d.open = !open; d.style.overflow = ''; delete d.dataset.open; };
  };
}
