import {mediaUrl} from '../data/media';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { photoKeys } from '../data/copy';

gsap.registerPlugin(ScrollTrigger);
const all = <T extends Element = HTMLElement>(s: string, root: ParentNode = document) => [...root.querySelectorAll<T>(s)];
const preference = document.querySelector<HTMLButtonElement>('#motion-preference')!;
const systemMotion = matchMedia('(prefers-reduced-motion: reduce)');
let override: string | null = null;
try { override = localStorage.getItem('quickintosh-motion'); } catch {}
let reduced = override ? override === 'reduce' : systemMotion.matches;
const videos = new Set(all<HTMLVideoElement>('video[data-source]'));
const visible = new Set<HTMLVideoElement>();
const manualPlayback = new Set<HTMLVideoElement>();
const releaseTimers = new Map<HTMLVideoElement, ReturnType<typeof setTimeout>>();
function syncMedia() {
  const modal = document.querySelector('dialog[open]');
  const candidates = [...visible].filter(v => {
    const scene = v.closest<HTMLElement>('[data-story-frame]');
    const story = scene?.closest<HTMLElement>('[data-story]');
    const inactive = story?.classList.contains('motion-story') && story.dataset.active !== scene?.dataset.storyFrame;
    return (!reduced || manualPlayback.has(v)) && !document.hidden && !v.closest('[hidden]') && !inactive && (!modal || modal.contains(v));
  }).map(v => {const r=v.getBoundingClientRect();return {v,distance:Math.abs((r.top+r.bottom)/2-innerHeight/2)};});
  candidates.sort((a,b) => a.distance-b.distance);
  // Keep both glass demonstrations running together while their section is visible.
  const glass = candidates.filter(c => c.v.closest('.glass-views'));
  const center = document.querySelector('.glass-views')?.getBoundingClientRect();
  const glassInView = center && center.top < innerHeight * .8 && center.bottom > innerHeight * .2;
  const selected = new Set((glassInView && glass.length === 2 ? glass : candidates.slice(0,2)).map(c=>c.v));
  for (const v of videos) {
    if (!selected.has(v)) {
      v.pause();
      if (!v.controls && (!visible.has(v) || v.closest('[hidden]')) && v.getAttribute('src') && !releaseTimers.has(v)) {
        releaseTimers.set(v, setTimeout(() => {
          releaseTimers.delete(v);
          if (!visible.has(v) || v.closest('[hidden]')) {v.removeAttribute('src');v.load();}
        },1500));
      }
      continue;
    }
    const release = releaseTimers.get(v); if (release) {clearTimeout(release);releaseTimers.delete(v);}
    if (!v.getAttribute('src')) {v.src=v.dataset.source!;v.load();}
    if (v.paused) void v.play().catch(() => {});
  }
}
const observer = new IntersectionObserver(entries => {
  for (const entry of entries) {
    const v = entry.target as HTMLVideoElement;
    if (entry.isIntersecting) visible.add(v); else visible.delete(v);
  }
  syncMedia();
}, {threshold: [0,.12,.5,.85,1]});
videos.forEach(v => {
  observer.observe(v);
  if (v.controls) {
    v.preload = 'metadata';
    v.src = v.dataset.source!;
    v.addEventListener('pointerdown', () => {manualPlayback.add(v);});
    v.addEventListener('keydown', () => {manualPlayback.add(v);});
    v.addEventListener('play', () => {manualPlayback.add(v);});
  }
});
document.addEventListener('visibilitychange', syncMedia);
document.addEventListener('scrollend', syncMedia, {passive:true});
let mediaScrollFrame = 0;
document.addEventListener('scroll', () => {if (!mediaScrollFrame) mediaScrollFrame = requestAnimationFrame(() => {mediaScrollFrame = 0; syncMedia();});}, {passive:true});

let motion: gsap.Context | undefined;
function configureMotion() {
  motion?.revert();
  const story = document.querySelector<HTMLElement>('[data-story]')!;
  story.classList.remove('motion-story');
  document.documentElement.dataset.motion = reduced ? 'reduced' : 'full';
  preference.setAttribute('aria-pressed', String(reduced));
  preference.textContent = reduced ? preference.dataset.reduced! : preference.dataset.normal!;
  if (!reduced) {
    motion = gsap.context(() => {
      gsap.fromTo('.desktop-arrival', {scale: .94, y: 28, rotateX: 4}, {scale: 1, y: 0, rotateX: 0, ease: 'none', scrollTrigger: {trigger: '.opening', start: 'top top', end: 'bottom 75%', scrub: .35}});
      story.classList.add('motion-story'); story.dataset.active = '0';
      const frames = all('[data-story-frame]', story);
      const copies = all('[data-story-copy]', story);
      const tl = gsap.timeline({scrollTrigger: {id: 'island-story', trigger: '.story-scene', start: () => `top ${innerWidth <= 700 ? 65 : 76}px`, end: () => `+=${innerHeight * 1.7}`, pin: true, scrub: .3, invalidateOnRefresh: true,
        onUpdate(self) { const next = String(Math.min(2, Math.floor(self.progress * 3))); if (story.dataset.active !== next) {story.dataset.active = next; syncMedia();} }
      }});
      tl.to({}, {duration: .65});
      for (let i = 1; i < frames.length; i++) {
        const at = i - .15;
        tl.to([frames[i-1], copies[i-1]], {autoAlpha: 0, y: -16, duration: .2}, at)
          .fromTo([frames[i], copies[i]], {autoAlpha: 0, y: 20}, {autoAlpha: 1, y: 0, duration: .25}, at + .1);
      }
      tl.to({}, {duration: .65});
      gsap.fromTo('.glass-view.first', {y: -45}, {y: 15, ease: 'none', scrollTrigger:{trigger: '.glass-section', start: 'top bottom', end: 'bottom top', scrub: .5}});
      gsap.fromTo('.glass-view.second', {y: 45}, {y: -15, ease: 'none', scrollTrigger:{trigger: '.glass-section', start: 'top bottom', end: 'bottom top', scrub: .5}});
    });
  }
  ScrollTrigger.refresh(); syncMedia();
}
preference.addEventListener('click', () => {
  reduced = !reduced; override = reduced ? 'reduce' : 'auto';
  try {localStorage.setItem('quickintosh-motion', override);} catch {}
  configureMotion();
});
systemMotion.addEventListener('change', () => { if (!override) {reduced = systemMotion.matches; configureMotion();} });
configureMotion();
void document.fonts.ready.then(() => ScrollTrigger.refresh());
window.addEventListener('load', () => ScrollTrigger.refresh(), {once:true});

const languagePicker = document.querySelector<HTMLElement>('#language-picker');
const languageTrigger = document.querySelector<HTMLButtonElement>('#language-trigger');
const languageMenu = document.querySelector<HTMLElement>('#language-menu');
function closeLanguageMenu(returnFocus = false) {
  if (!languagePicker || !languageTrigger || !languageMenu) return;
  languageMenu.hidden = true;
  languageTrigger.setAttribute('aria-expanded', 'false');
  if (returnFocus) languageTrigger.focus();
}
languageTrigger?.addEventListener('click', () => {
  if (!languageMenu || !languageTrigger) return;
  const open = languageMenu.hidden;
  languageMenu.hidden = !open;
  languageTrigger.setAttribute('aria-expanded', String(open));
  if (open) languageMenu.querySelector<HTMLAnchorElement>('[aria-current="page"]')?.focus();
});
document.addEventListener('pointerdown', event => {
  if (languagePicker && !languagePicker.contains(event.target as Node)) closeLanguageMenu();
});
languagePicker?.addEventListener('keydown', event => {
  if ((event as KeyboardEvent).key === 'Escape') {
    (event as KeyboardEvent).preventDefault();
    closeLanguageMenu(true);
  }
});
for (const deck of all('[data-deck]')) {
  const tabs = all<HTMLButtonElement>('[data-deck-tab]', deck);
  const panels = all<HTMLElement>('[role=tabpanel]', deck);
  function choose(index: number, focus = false) {
    tabs.forEach((tab,i) => {tab.setAttribute('aria-selected', String(i === index)); tab.tabIndex = i === index ? 0 : -1;});
    panels.forEach((panel,i) => panel.hidden = i !== index);
    if (focus) tabs[index].focus();
    syncMedia();
  }
  tabs.forEach((tab,i) => {
    tab.addEventListener('click', () => choose(i));
    tab.addEventListener('keydown', event => {
      let next = i;
      if (event.key === 'ArrowRight') next = (i+1)%tabs.length;
      else if (event.key === 'ArrowLeft') next = (i+tabs.length-1)%tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length-1;
      else return;
      event.preventDefault(); choose(next,true);
    });
  });
}
const activities = all<HTMLButtonElement>('[data-activity]');
activities.forEach((button,i) => button.addEventListener('click', () => {
  activities.forEach((b,j) => b.setAttribute('aria-pressed',String(i===j)));
  all<HTMLElement>('[data-activity-scene]').forEach((scene,j) => scene.hidden = i!==j); syncMedia();
}));
for (const compare of all<HTMLElement>('[data-compare]')) {
  compare.querySelector<HTMLInputElement>('input')!.addEventListener('input', event => {
    compare.style.setProperty('--reveal',`${(event.target as HTMLInputElement).value}%`);
  });
}
let category = 'all';
const search = document.querySelector<HTMLInputElement>('#library-search')!;
const entries = all<HTMLButtonElement>('[data-feature]');
function filter() {
  const term = search.value.trim().normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase();
  let count = 0;
  entries.forEach(entry => {
    const label = entry.dataset.label!.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase();
    entry.hidden = !(category === 'all' || entry.dataset.category === category) || !label.includes(term);
    if (!entry.hidden) count++;
  });
  document.querySelector<HTMLElement>('#no-features')!.hidden = count !== 0;
  ScrollTrigger.refresh();
}
all<HTMLButtonElement>('[data-category-filter]').forEach(button => button.addEventListener('click', () => {
  category = button.dataset.categoryFilter!;
  all('[data-category-filter]').forEach(b => b.setAttribute('aria-pressed',String(b===button))); filter();
}));
search.addEventListener('input',filter);
const dialog = document.querySelector<HTMLDialogElement>('#feature-dialog')!;
const media = dialog.querySelector<HTMLElement>('.dialog-media')!;
let origin: HTMLButtonElement | null = null;
entries.forEach(button => button.addEventListener('click', () => {
  origin = button; const key = button.dataset.feature!;
  dialog.querySelector('h2')!.textContent = button.dataset.label!;
  const base = dialog.dataset.base!;
  if (photoKeys.has(key)) {
    const img = new Image(); img.src = mediaUrl(base,`${key}.webp`); img.alt = button.dataset.label!; media.replaceChildren(img);
  } else {
    const v = document.createElement('video'); v.muted = true; v.loop = true; v.playsInline = true; v.controls = false;
    v.poster = mediaUrl(base,`${key}.webp`); v.dataset.source = mediaUrl(base,`${key === 'quick-look' ? 'quick-look-demo' : key}.mp4`);
    v.setAttribute('aria-label',button.dataset.label!); media.replaceChildren(v); videos.add(v); observer.observe(v);
  }
  dialog.showModal(); document.body.classList.add('dialog-open');
  videos.forEach(v => {if (!dialog.contains(v)) {visible.delete(v); v.pause();}});
}));
dialog.querySelector('[data-close-dialog]')!.addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {if (event.target === dialog) {const r=dialog.getBoundingClientRect(); if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom) dialog.close();}});
dialog.addEventListener('close', () => {
  media.querySelectorAll('video').forEach(v => {v.pause(); const release=releaseTimers.get(v); if(release)clearTimeout(release); releaseTimers.delete(v); observer.unobserve(v); videos.delete(v); visible.delete(v); v.removeAttribute('src'); v.load();});
  media.replaceChildren(); document.body.classList.remove('dialog-open'); origin?.focus();
  videos.forEach(v => {const r=v.getBoundingClientRect();if(r.bottom>0&&r.top<innerHeight&&r.width>0) visible.add(v);}); syncMedia();
});

const copyInstall = document.querySelector<HTMLButtonElement>('[data-copy-install]');
const installCode = document.querySelector('.install-command code');
const copyStatus = document.querySelector('[data-copy-status]');
const copyLabel = copyInstall?.querySelector('span');
if (copyInstall && installCode && copyStatus && copyLabel) {
  const original = copyLabel.textContent;
  let reset: number | undefined;
  copyInstall.addEventListener('click', async () => {
    window.clearTimeout(reset);
    delete copyInstall.dataset.done;
    copyLabel.textContent = original;
    copyStatus.textContent = '';
    copyStatus.className = 'sr-only';
    try {
      await navigator.clipboard.writeText(installCode.textContent || '');
      copyInstall.dataset.done = '';
      copyLabel.textContent = copyStatus.textContent = copyInstall.dataset.copied || original;
      reset = window.setTimeout(() => {
        delete copyInstall.dataset.done;
        copyLabel.textContent = original;
        copyStatus.textContent = '';
      }, 2000);
    } catch {
      const range = document.createRange();
      range.selectNodeContents(installCode);
      const selection = window.getSelection();
      selection?.removeAllRanges();
      selection?.addRange(range);
      copyStatus.className = 'copy-hint';
      copyStatus.textContent = copyInstall.dataset.manual || '';
    }
  });
}
