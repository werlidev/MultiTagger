'use strict';
(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const themeQuery = matchMedia('(prefers-color-scheme: dark)');
  const motionQuery = matchMedia('(prefers-reduced-motion: reduce)');
  const colors = [
    ['violet-red', 'Violet red', '#c71585'],
    ['gold', 'Gold', '#b8860b'],
    ['brick-red', 'Brick red', '#b22222'],
    ['plum', 'Plum', '#8e4585'],
    ['orchid', 'Orchid', '#b347a3'],
    ['mint-dark', 'Mint dark', '#2f7d5f'],
    ['purple', 'Purple', '#7c3aed'],
    ['indigo', 'Indigo', '#4f46e5'],
    ['crimson', 'Crimson', '#be123c'],
    ['blue', 'Blue', '#2563eb'],
    ['teal', 'Teal', '#315d49'],
    ['pink', 'Pink', '#db2777'],
    ['amber', 'Amber', '#b45309'],
    ['slate', 'Slate', '#475569'],
    ['emerald', 'Emerald', '#059669'],
    ['cyan', 'Cyan', '#0e7490'],
    ['coral', 'Coral', '#c2413b'],
    ['rose', 'Rose', '#e11d48'],
    ['coffee', 'Coffee', '#7b4b2a'],
    ['graphite', 'Graphite', '#4b5563'],
    ['custom', 'Custom', 'conic-gradient(from 20deg,#f43f5e,#f59e0b,#22c55e,#06b6d4,#6366f1,#d946ef,#f43f5e)'],
  ];
  const PAGES = [
    {id: 'pixai', label: 'PixAI', icon: 'i-spark'},
    {id: 'tag', label: 'WD', icon: 'i-tag'},
    {id: 'caption', label: 'Caption', icon: 'i-caption'},
    {id: 'ground', label: 'Grounding', icon: 'i-box'},
    {id: 'clothes', label: 'Clothes', icon: 'i-shirt'},
    {id: 'upscale', label: 'Upscale', icon: 'i-upscale'},
    {id: 'meta', label: 'Metadata', icon: 'i-layers'},
    {id: 'history', label: 'History', icon: 'i-history'},
    {id: 'settings', label: 'Settings', icon: 'i-sliders'},
  ];
  const PAGE_LABELS = Object.fromEntries(PAGES.map(item => [item.id, item.label]));
  const FIT_MAP = {
    cover: ['cover', 'no-repeat', 'center'],
    contain: ['contain', 'no-repeat', 'center'],
    stretch: ['100% 100%', 'no-repeat', 'center'],
    tile: ['auto', 'repeat', 'left top'],
    center: ['auto', 'no-repeat', 'center'],
  };
  const TIPS = {
    general: [
      'Did you ever try pasting your images with Ctrl+V? The clipboard is right there.',
      'What would happen if you copied an image and pressed Ctrl+V here? What about several?',
      'You can drop files straight onto a gallery, too.',
      'Lost in a wall of tags? Press Ctrl+F and search the outputs on any tab. Drag the search bar wherever you want it.',
      'Right-click a panel to pin it, move it, make it wide, or reset the layout.',
      'The arrow on a panel folds it away. It keeps working while closed.',
      'Every setting saves itself. No Apply button, no ceremony.',
      'The window remembers its size. Make it yours once.',
      'On a phone, swipe left or right to switch tabs. Hold a tab only if you want to reorder it.',
      'Use the collapse button in a sidebar header. The thin edge handles bring it back.',
      'Panels can be dragged around. If it gets weird, Reset layout fixes it.',
      'A wallpaper can tint the whole app automatically. If you turn it on...',
      'Ctrl+F searches captions as well as tags. Try it on the Caption tab.',
      'Paste a link instead of a file when the image lives on the internet.',
      'The gallery takes images and short videos. Videos become frames.',
      'Transparency plus a wallpaper is the cozy mode. You are welcome.',
    ],
    pixai: [
      'PixAI v1.0 splits IP and style tags, which is handy for anime prompts.',
      'Thresholds are saved per tab. Tune once, reuse forever.',
      'PixAI v0.9 is lighter; v1.0 knows more about style.',
      'Create a prompt after tagging and the tags become a sentence.',
      'IP detection is not magic, but it is close. Check the IPS box.',
      'If a tag looks wrong, lower the general threshold and run again.',
      'The model downloads on the first Start, then stays in models/pixai.',
      'Combine PixAI with WD when you want two opinions on the same image.',
      'Ctrl+F finds a specific tag in the outputs.',
    ],
    tag: [
      'Two models are better than one: pick a second WD model to merge tags.',
      'MCut lets the scores choose the cutoff. Try it on a messy image.',
      'Prepend and append are great for a style you always use.',
      'Character tags and general tags live in separate boxes until you merge them.',
      'The first Start downloads the model. After that it is local and quick.',
      'Low confidence tags? Nudge the general threshold down a little.',
      'Copy a single output with its Copy button, or grab the whole prompt.',
      'The second WD model runs after the first and the tags are merged.',
      'Ctrl+F searches the tagged output, including the categorized list.',
    ],
    caption: [
      'A caption is just a sentence. Add a request to steer the vibe.',
      'Temperature is chaos in a slider. 0.6 is a good place to start.',
      'Ask for a product caption, a poem, or a dry description. It listens.',
      'The captioner runs on the GPU when CUDA is around, CPU otherwise.',
      'More output tokens means more room to ramble.',
      'Caption all works through the gallery one image at a time.',
      'The model unloads before tagging so your card can breathe.',
      'Custom category plus your request is the secret combo.',
      'Ctrl+F finds a phrase across every caption in the gallery.',
      'Paste an image with Ctrl+V, then press Caption all. That is the whole workflow.',
    ],
    ground: [
      'The model reads the caption with numbered words, then answers with boxes.',
      'Words it can point at get a coloured chip. Style words stay plain.',
      'Boxes and Labels can be turned off without losing the result.',
      'Hover a phrase to light up its box; hover a box to light up its words.',
      'Write your own caption, or let Qwen write one first.',
      'One caption can put the same phrase on several boxes, one per instance.',
      'Boxes are saved as image.boxes.txt next to the caption, the AI Toolkit way.',
      'A caption file beside the image is loaded automatically when you add it.',
      'The 2B model runs in float16, splitting with the CPU when it has to.',
      'Ground this image does one. Ground all does the whole gallery.',
    ],
    clothes: [
      'Both parsers are trained on photos of people. Anime is outside the training set.',
      'The mask view shows every category it found; the ticked ones are solid.',
      'Changing categories after a run re-renders from the label map. No second inference.',
      'Nothing ticked? The detected clothing decides what to keep.',
      'Transparent returns a PNG with alpha. White, Black, and Green return an opaque image.',
      'The FASHN parser knows dresses and jewelry; the ATR parser knows left and right shoes.',
      'Percentages are the share of the whole photo, not of the person.',
      'A photo with no clothing in it gets a warning, not a broken cut-out.',
      'The model stays in VRAM until another tab runs. The other tabs unload it first.',
      'Big photos are downscaled before inference. Drop the max side if the card complains.',
    ],
    meta: [
      'ComfyUI writes the whole workflow into the PNG. This tab reads it.',      'No model, no download, no waiting. Just the recipe inside the file.',
      'PNG and WebP keep metadata best. JPEG often throws it away.',
      'Sampling, prompts, models, LoRAs, and every node live here now.',
      'Copy any field with its Copy button.',
      'Drop a ComfyUI image here to see the seed and sampler.',
      'A1111, NovelAI, and InvokeAI blocks are recognised too, not only ComfyUI.',
    ],
    upscale: [
      '×1 restores softness at the original size. ×2 and ×4 change the dimensions.',
      'Creativity is a flow timestep. 0 preserves, 8 invents texture.',
      'The Q8_0 transformer is 4.2 GB and stays in models after the first run.',
      'Compare, Result and Original are three views of the same pair. Drag the divider.',
      'PNG keeps the recipe in its metadata. The History tab can read it later.',
      'Send a result back to the gallery to upscale it again. ×2 twice is ×4.',
      'The Workflow tab is the same model as a node graph. Change a node, then run it.',
      'Tile overlap hides seams. 25% is the model default; 0 is the quick draft.',
      'Detail polish is a light unsharp mask after the model. 10–20 is plenty.',
      'The recipe is saved beside the result and in the zip, so a run can be reproduced.',
    ],
    history: [
      'Every run keeps its images, tags, and caption here. Nothing is added by hand.',
      'Search a tag, a filename, or a phrase from a caption. The history listens.',
      'Save the image or the whole zip without opening the outputs folder.',
      'The Runs panel opens the exact folder for a previous run.',
      'History is read-only on purpose. It is your archive, not another gallery.',
      'Click an image once to select it. Click it again to preview it.',
      'Older runs are still here, even after the gallery is cleared.',
      'The At a glance panel counts every image the app has kept.',
    ],
    settings: [
      'Colors, wallpaper, tabs, panels. This is the LEGO box.',
      'Pick Violet red, or go wild with the color picker.',
      'A wallpaper can tint the whole app automatically.',
      'Turn on the local server to use MultiTagger from your phone.',
      'Change the port if 8765 is already taken.',
      'Tips can be turned off. We will not be offended.',
      'Transparency looks great with a wallpaper behind it.',
      'Reset layout puts every panel back where it started.',
      'Drag a tab to reorder it. On a phone, swipe to switch tabs, and hold a tab before dragging it.',
      'The thin edge handles restore a sidebar or tab bar after you collapse it.',
      'Drag a tab into the right sidebar to keep it there; its small arrow brings it back.',
      'The GPU card below updates its VRAM while you watch.',
    ],
  };
  const EMPTY_TAG_FIELDS = [
    {id: 'character', label: 'Character tags', rows: 3, placeholder: 'Character tags appear here.'},
    {id: 'output', label: 'General tags', rows: 6, placeholder: 'Tags appear here.'},
    {id: 'categorized', label: 'Categorized tags', rows: 6, placeholder: 'Categorized tags appear here.'},
    {id: 'list', label: 'Categorized list', rows: 8, placeholder: 'The categorized list appears here.'},
  ];
  const EMPTY_PIXAI_V09 = [
    {id: 'character', label: 'Character tags', rows: 3, placeholder: 'Character tags appear here.'},
    {id: 'general', label: 'General tags', rows: 4, placeholder: 'General tags appear here.'},
    {id: 'ips', label: 'IPS detection', rows: 4, placeholder: 'IP detection appears here.'},
    {id: 'combined', label: 'Combined tags', rows: 6, placeholder: 'Combined tags appear here.'},
  ];
  const EMPTY_PIXAI_V10 = [
    {id: 'character', label: 'Character tags', rows: 3, placeholder: 'Character tags appear here.'},
    {id: 'general', label: 'General tags', rows: 4, placeholder: 'General tags appear here.'},
    {id: 'copyright', label: 'Copyright / IP', rows: 3, placeholder: 'Copyright and IP tags appear here.'},
    {id: 'style', label: 'Style tags', rows: 3, placeholder: 'Style tags appear here.'},
    {id: 'meta', label: 'Meta tags', rows: 2, placeholder: 'Meta tags appear here.'},
    {id: 'combined', label: 'Combined tags', rows: 6, placeholder: 'Combined tags appear here.'},
  ];

  const galleries = {tag: [], pixai: [], caption: [], ground: [], clothes: [], upscale: [], comfy: []};
  const results = {tag: {}, pixai: {}, caption: {}, ground: {}, clothes: {}, upscale: {}};
  const comfyBrief = {};
  const comfyDetail = new Map();
  const jsonCache = new Map();
  const upscalePreviewCache = new Map();
  let selected = {tag: null, pixai: null, caption: null, ground: null, clothes: null, upscale: null, comfy: null};
  let lastClicked = {tag: null, pixai: null, caption: null, ground: null, clothes: null, upscale: null, comfy: null, history: null};
  let historyState = {
    items: [],
    byId: new Map(),
    selected: null,
    query: '',
    kind: 'all',
    offset: 0,
    total: 0,
    hasMore: false,
    loading: false,
    pending: false,
    pendingReset: false,
    ratingBusy: false,
    loaded: false,
    runs: [],
    stats: null,
  };
  let historySearchTimer = null;
  let comfyJsonWhich = 'workflow';
  let comfyOnlyActive = false;
  let comfyNodes = [];
  let comfyDetailToken = 0;
  let page = 'pixai';
  let state = null;
  let api = null;
  let webMode = false;
  let started = false;
  let runningPage = '';
  let toastTimer;
  let promptTarget = 'pixai';
  const groundCaptions = {};
  const GROUND_PALETTE = ['#d94f4f', '#4c9c4b', '#3a72c9', '#c9a227', '#a44fb8', '#2b9e9e', '#c46a2a', '#7a5fd0', '#c2407f', '#5a9c3c', '#2f87b8', '#b09421', '#8b4fc9', '#2c9476', '#bd5433', '#6f83c9'];
  let groundPinned = -1;
  const clothesSelection = {};
  let clothesView = 'cutout';
  let clothesRenderToken = 0;
  let clothesRenderTimer = null;
  let previewState = null;
  let previewToken = 0;
  const upscaleState = {
    view: 'studio',
    stageMode: 'compare',
    zoom: 0,
    compare: 0.5,
    panX: 0,
    panY: 0,
    dragging: false,
    dragX: 0,
    dragY: 0,
    lastPolish: 15,
    sourceUrl: '',
    sourceId: '',
    token: 0,
  };
  const upscaleWorkflow = {
    selected: 'source',
    positions: {},
    loaded: false,
    fit: false,
    fitInitialized: false,
    dragging: null,
  };
  let linkTarget = 'pixai';
  let resizeFrame = 0;
  let layoutDefaults = {};
  let wallpaperInfo = {url: '', name: '', enabled: false, fit: 'cover', blur: 0, dim: 20, auto_color: false};
  let wallpaperAccent = '';
  let tipTimer = null;
  let tipRotating = false;
  let menuPanel = null;
  let findMatches = [];
  let findIndex = -1;
  let findQuery = '';
  let findVisited = false;
  let progressSince = 0;
  let progressBusy = false;
  let gpuBusy = false;
  let tabDragged = false;
  let tabControlsWide = window.innerWidth > 760;
  let panelSaveTimer = null;
  let panelLayoutFrame = 0;
  let panelObserver = null;
  const panelLayoutPages = new Set();
  const resetConfirmTimers = new WeakMap();
  const motionTimers = new WeakMap();
  let colorIntent = null;
  let customColorIntent = null;
  let findDrag = null;
  const FIND_POSITION_KEY = 'multiTagger.findPosition';
  const MOTION_PRESETS = {
    rise: {page: 'motion-page-rise', panel: 'motion-panel-rise', nav: 'motion-nav-pop'},
    slide: {page: 'motion-page-slide', panel: 'motion-panel-slide', nav: 'motion-nav-sweep'},
    pop: {page: 'motion-page-pop', panel: 'motion-panel-pop', nav: 'motion-nav-pop'},
    blur: {page: 'motion-page-blur', panel: 'motion-panel-blur', nav: 'motion-nav-fade'},
    zoom: {page: 'motion-page-zoom', panel: 'motion-panel-zoom', nav: 'motion-nav-pop'},
    flip: {page: 'motion-page-flip', panel: 'motion-panel-flip', nav: 'motion-nav-tilt'},
    swing: {page: 'motion-page-swing', panel: 'motion-panel-swing', nav: 'motion-nav-sweep'},
    fade: {page: 'motion-page-fade', panel: 'motion-panel-fade', nav: 'motion-nav-fade'},
    drift: {page: 'motion-page-drift', panel: 'motion-panel-drift', nav: 'motion-nav-tilt'},
  };
  const PAGE_MOTIONS = ['motion-page-rise', 'motion-page-slide', 'motion-page-pop', 'motion-page-blur', 'motion-page-zoom', 'motion-page-flip', 'motion-page-swing', 'motion-page-fade', 'motion-page-drift'];
  const PANEL_MOTIONS = ['motion-panel-rise', 'motion-panel-slide', 'motion-panel-pop', 'motion-panel-tilt', 'motion-panel-blur', 'motion-panel-zoom', 'motion-panel-flip', 'motion-panel-swing', 'motion-panel-fade', 'motion-panel-drift'];
  const NAV_MOTIONS = ['motion-nav-pop', 'motion-nav-sweep', 'motion-nav-fade', 'motion-nav-tilt'];
  const PANEL_FALLBACK_TITLES = {
    'pixai-model': 'Model settings',
    'tag-model': 'Model settings',
    'caption-model': 'Model settings',
  };

  const motionChoice = () => state?.preferences?.motion || 'system';

  const motionPreset = choice => Object.prototype.hasOwnProperty.call(MOTION_PRESETS, choice) ? MOTION_PRESETS[choice] : null;

  const reduced = () => motionChoice() === 'reduced' || (motionChoice() === 'system' && motionQuery.matches);

  function selectedMotion() {
    const choice = motionChoice();
    if (choice === 'full') return {page: PAGE_MOTIONS, panel: PANEL_MOTIONS, nav: NAV_MOTIONS};
    const preset = motionPreset(choice);
    return preset ? {page: [preset.page], panel: [preset.panel], nav: [preset.nav]} : null;
  }

  function fullMotion() {
    return !!selectedMotion();
  }

  function clearMotionTimers(element, classes) {
    classes.forEach(name => element.classList.remove(name));
    const timers = motionTimers.get(element);
    if (!timers) return;
    timers.forEach(timer => clearTimeout(timer));
    timers.clear();
  }

  function runMotion(element, classes, duration, delay = 0) {
    if (!element || !classes.length) return;
    clearMotionTimers(element, classes);
    void element.offsetWidth;
    const chosen = classes[Math.floor(Math.random() * classes.length)];
    element.style.setProperty('--motion-delay', `${Math.max(0, delay)}ms`);
    element.classList.add(chosen);
    const timers = motionTimers.get(element) || new Set();
    motionTimers.set(element, timers);
    const timer = setTimeout(() => {
      element.classList.remove(chosen);
      timers.delete(timer);
    }, duration + Math.max(0, delay) + 40);
    timers.add(timer);
  }

  function animatePageMotion(pageId, initial = false) {
    const motion = selectedMotion();
    if (initial || !motion) return;
    const pageEl = $(`#page-${pageId}`);
    if (!pageEl) return;
    runMotion(pageEl, motion.page, 420);
    $$('.work-grid > .panel[data-panel]', pageEl).forEach((panel, index) => {
      if (panel.hidden) return;
      runMotion(panel, motion.panel, 380, Math.min(index, 8) * 18 + Math.round(Math.random() * 48));
    });
    $$('.nav-item.selected').forEach(item => runMotion(item, motion.nav, 320));
  }

  function toast(message, error = false) {
    if (!message) return;
    const el = $('#toast');
    if (!el) return;
    clearTimeout(toastTimer);
    $('span', el).textContent = message;
    $('use', el).setAttribute('href', `#i-${error ? 'help' : 'check'}`);
    el.hidden = false;
    toastTimer = setTimeout(() => { el.hidden = true; }, error ? 7000 : 3200);
  }

  function copyToClipboard(text) {
    const legacy = () => new Promise((resolve, reject) => {
      const area = document.createElement('textarea');
      area.value = text;
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.append(area);
      area.select();
      try {
        if (document.execCommand('copy')) resolve();
        else reject(new Error('copy failed'));
      } catch (error) {
        reject(error);
      } finally {
        area.remove();
      }
    });
    if (!navigator.clipboard?.writeText) return legacy();
    return navigator.clipboard.writeText(text).catch(legacy);
  }

  async function call(name, ...args) {
    if (webMode) {
      let response;
      try {
        response = await fetch('/api/' + encodeURIComponent(name), {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({args}),
        });
      } catch {
        throw new Error('Could not reach MultiTagger. Is the local server still on?');
      }
      if (!response.ok) {
        let message = await response.text();
        try { const parsed = JSON.parse(message); message = parsed.error || message; } catch { /* Plain text is fine. */ }
        throw new Error(message || 'The request failed.');
      }
      return response.json();
    }
    if (!api) throw new Error('The window is still starting.');
    try { return await api[name](...args); }
    catch (error) { throw new Error(String(error.message || error).replace(/^(ValueError|TypeError):\s*/, '')); }
  }

  function resolvedTheme(theme) {
    if (theme === 'system') return themeQuery.matches ? 'dark' : 'light';
    return theme === 'light' ? 'light' : 'dark';
  }

  function normalizeTabOrder() {
    const ids = PAGES.map(item => item.id);
    const saved = Array.isArray(state?.preferences?.tab_order) ? state.preferences.tab_order : [];
    const order = saved.filter(id => ids.includes(id));
    ids.forEach(id => { if (!order.includes(id)) order.push(id); });
    return order;
  }

  function startupTab() {
    const preferred = state?.preferences?.default_tab;
    if (preferred === 'first') {
      const order = normalizeTabOrder();
      const rail = rightRailOpen() ? new Set(normalizeRightTabs()) : new Set();
      return order.find(id => !rail.has(id)) || order[0] || 'pixai';
    }
    if (PAGES.some(item => item.id === preferred)) return preferred;
    return 'pixai';
  }

  function normalizeRightTabs() {
    const ids = PAGES.map(item => item.id);
    const saved = Array.isArray(state?.preferences?.right_tabs) ? state.preferences.right_tabs : [];
    return saved.filter(id => ids.includes(id));
  }

  // ---------------------------------------------------------------- colors
  function hexToRgb(hex) {
    const match = /^#?([0-9a-f]{6})$/i.exec(String(hex || '').trim());
    if (!match) return null;
    const value = parseInt(match[1], 16);
    return {r: (value >> 16) & 255, g: (value >> 8) & 255, b: value & 255};
  }

  function rgbToHex(rgb) {
    if (!rgb) return '#c71585';
    const part = value => Math.max(0, Math.min(255, Math.round(Number(value) || 0))).toString(16).padStart(2, '0');
    return `#${part(rgb.r)}${part(rgb.g)}${part(rgb.b)}`;
  }

  function shade(hex, percent) {
    const rgb = hexToRgb(hex);
    if (!rgb) return hex;
    const factor = 1 + Number(percent) / 100;
    return rgbToHex({r: rgb.r * factor, g: rgb.g * factor, b: rgb.b * factor});
  }

  function applyCustomAccent(hex) {
    const rgb = hexToRgb(hex);
    if (!rgb) return;
    const luminance = (0.2126 * rgb.r + 0.7152 * rgb.g + 0.0722 * rgb.b) / 255;
    const root = document.documentElement.style;
    root.setProperty('--custom-accent', rgbToHex(rgb));
    root.setProperty('--custom-on-accent', luminance > 0.62 ? '#151515' : '#ffffff');
    root.setProperty('--custom-accent-hover', shade(rgbToHex(rgb), luminance > 0.62 ? -14 : 14));
  }

  function setColorFields(hex, onlyPreview = false) {
    const rgb = hexToRgb(hex);
    if (!rgb) return;
    const value = rgbToHex(rgb);
    const picker = $('#custom-color');
    const preview = $('#custom-color-preview');
    if (picker) picker.value = value;
    if (preview) preview.style.background = value;
    if (onlyPreview) return;
    const hexInput = $('#color-hex');
    const rgbInput = $('#color-rgb');
    if (hexInput && document.activeElement !== hexInput) hexInput.value = value.toUpperCase();
    if (rgbInput && document.activeElement !== rgbInput) rgbInput.value = `${rgb.r}, ${rgb.g}, ${rgb.b}`;
  }

  async function setCustomColor(hex) {
    const rgb = hexToRgb(hex);
    if (!rgb) return;
    const value = rgbToHex(rgb);
    colorIntent = 'custom';
    customColorIntent = value;
    setColorFields(value);
    applyCustomAccent(value);
    document.documentElement.dataset.color = 'custom';
    if (state?.preferences?.wallpaper_auto_color) await savePref('wallpaper_auto_color', false);
    await savePref('custom_color', value);
    if (colorIntent === 'custom') await savePref('color', 'custom');
  }

  function applyColorScheme() {
    if (!state) return;
    const prefs = state.preferences;
    if (colorIntent === null) colorIntent = prefs.color || 'violet-red';
    const auto = !!prefs.wallpaper_auto_color && !!wallpaperInfo?.url && !!wallpaperAccent;
    const shown = auto ? 'custom' : (colorIntent || prefs.color || 'violet-red');
    const custom = customColorIntent || prefs.custom_color || '#c71585';
    if (shown === 'custom') applyCustomAccent(auto ? wallpaperAccent : custom);
    document.documentElement.dataset.color = shown;
    $$('input[name=color]').forEach(el => { el.checked = el.value === shown; });
    setColorFields(auto ? wallpaperAccent : custom);
  }

  function extractAccent(url) {
    return new Promise(resolve => {
      const image = new Image();
      image.onload = () => {
        try {
          const size = 56;
          const canvas = document.createElement('canvas');
          canvas.width = size;
          canvas.height = size;
          const context = canvas.getContext('2d', {willReadFrequently: true});
          context.drawImage(image, 0, 0, size, size);
          const data = context.getImageData(0, 0, size, size).data;
          let best = null;
          let bestScore = -1;
          let sum = [0, 0, 0];
          let count = 0;
          for (let index = 0; index < data.length; index += 4) {
            const r = data[index];
            const g = data[index + 1];
            const b = data[index + 2];
            const a = data[index + 3];
            if (a < 200) continue;
            const max = Math.max(r, g, b);
            const min = Math.min(r, g, b);
            const saturation = max === 0 ? 0 : (max - min) / max;
            const value = max / 255;
            const score = saturation * 0.78 + value * 0.22;
            if (score > bestScore) { bestScore = score; best = {r, g, b}; }
            if (saturation > 0.12 && value > 0.12) {
              sum[0] += r; sum[1] += g; sum[2] += b; count += 1;
            }
          }
          if (count > 12) best = {r: sum[0] / count, g: sum[1] / count, b: sum[2] / count};
          resolve(best ? rgbToHex(best) : '');
        } catch { resolve(''); }
      };
      image.onerror = () => resolve('');
      image.src = url;
    });
  }

  // -------------------------------------------------------------- wallpaper
  function applyWallpaperStyles() {
    if (!state) return;
    const prefs = state.preferences;
    const has = !!wallpaperInfo?.url;
    document.body.classList.toggle('has-wallpaper', has);
    const image = $('#wallpaper-image');
    const dim = $('#wallpaper-shade');
    if (!image) return;
    if (!has) {
      image.style.backgroundImage = '';
      if (dim) dim.style.opacity = '0';
      return;
    }
    const fit = FIT_MAP[prefs.wallpaper_fit] ? prefs.wallpaper_fit : 'cover';
    const [size, repeat, position] = FIT_MAP[fit];
    image.style.backgroundImage = `url("${wallpaperInfo.url}")`;
    image.style.backgroundSize = size;
    image.style.backgroundRepeat = repeat;
    image.style.backgroundPosition = position;
    image.style.filter = `blur(${Number(prefs.wallpaper_blur) || 0}px)`;
    if (dim) dim.style.opacity = String((Number(prefs.wallpaper_dim) || 0) / 100);
  }

  function updateWallpaperSettings() {
    const has = !!wallpaperInfo?.url;
    const name = $('#wallpaper-name');
    const note = $('#wallpaper-note');
    const clear = $('#wallpaper-clear');
    if (name) name.textContent = has ? (wallpaperInfo.name || 'Wallpaper') : 'No wallpaper';
    if (note) note.textContent = has ? 'Saved with your preferences. Pick a fit below.' : 'JPG, PNG, WebP, BMP, GIF, or AVIF.';
    if (clear) clear.disabled = !has;
  }

  async function loadWallpaper() {
    try { wallpaperInfo = await call('get_wallpaper'); }
    catch { wallpaperInfo = {url: '', name: '', enabled: false, fit: 'cover', blur: 0, dim: 20, auto_color: false}; }
    wallpaperAccent = '';
    if (wallpaperInfo?.url && state?.preferences?.wallpaper_auto_color) wallpaperAccent = await extractAccent(wallpaperInfo.url);
    applyWallpaperStyles();
    updateWallpaperSettings();
    applyColorScheme();
  }

  async function afterWallpaperChange() {
    wallpaperAccent = '';
    if (wallpaperInfo?.url && state?.preferences?.wallpaper_auto_color) wallpaperAccent = await extractAccent(wallpaperInfo.url);
    applyPreferences();
    applyWallpaperStyles();
    updateWallpaperSettings();
    applyColorScheme();
  }

  // ---------------------------------------------------------------- font
  function applyFont(font) {
    const style = $('#custom-font');
    if (!style) return;
    if (font?.url && font?.family) {
      style.textContent = `@font-face{font-family:"${font.family}";src:url("${font.url}");font-display:swap}`;
      document.documentElement.style.setProperty('--ui-font', `"${font.family}"`);
      $('#font-name').textContent = font.name || 'Custom font';
      $('#font-note').textContent = 'Custom font. Saved with your preferences.';
      $('#font-clear').disabled = false;
    } else {
      style.textContent = '';
      document.documentElement.style.removeProperty('--ui-font');
      $('#font-name').textContent = 'Courier New (default)';
      $('#font-note').textContent = 'TTF, OTF, WOFF, or WOFF2.';
      $('#font-clear').disabled = true;
    }
    if (font?.error) toast(font.error, true);
  }

  // -------------------------------------------------------------- galleries
  function emptyFields(which) {
    if (which === 'tag') return EMPTY_TAG_FIELDS;
    if (which === 'pixai') {
      const model = $('#pixai-model')?.value || '';
      return model.includes('v1.0') ? EMPTY_PIXAI_V10 : EMPTY_PIXAI_V09;
    }
    return [];
  }

  function formatBytes(value) {
    const bytes = Number(value);
    if (!Number.isFinite(bytes) || bytes <= 0) return '—';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1048576).toFixed(1)} MB`;
  }

  function autoGrow(el) {
    if (!el || el.tagName !== 'TEXTAREA') return;
    if (el.dataset.fixedHeight === '1') return;
    el.style.height = 'auto';
    const border = Math.max(0, el.offsetHeight - el.clientHeight);
    el.style.height = `${el.scrollHeight + border}px`;
  }

  function growAll(root = document) {
    $$('textarea', root).forEach(autoGrow);
  }

  function scheduleGrow() {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => {
      growAll();
      layoutAllVisibleWorkGrids();
    });
  }

  // ------------------------------------------------------------ preferences
  function applyPreferences() {
    if (!state) return;
    const prefs = state.preferences;
    document.documentElement.dataset.theme = resolvedTheme(prefs.theme);
    document.documentElement.dataset.motion = motionPreset(prefs.motion) ? 'full' : (prefs.motion || 'system');
    const tabLayout = prefs.tab_layout === 'horizontal' ? 'horizontal' : 'vertical';
    document.documentElement.dataset.tabs = tabLayout;
    const legacyHidden = !!prefs.sidebars_hidden;
    const leftHidden = prefs.left_hidden === undefined ? legacyHidden : !!prefs.left_hidden;
    const rightHidden = prefs.right_hidden === undefined ? legacyHidden : !!prefs.right_hidden;
    const tabbarHidden = prefs.tabbar_hidden === undefined ? legacyHidden : !!prefs.tabbar_hidden;
    document.body.classList.toggle('left-hidden', leftHidden);
    document.body.classList.toggle('right-hidden', rightHidden);
    document.body.classList.toggle('tabbar-hidden', tabbarHidden);
    document.body.classList.toggle('chrome-hidden', leftHidden && rightHidden && tabbarHidden);
    updateChromeToggle();
    document.body.classList.toggle('layout-editing', prefs.layout_editing !== false);
    document.body.classList.toggle('tips-off', prefs.tips === false);
    document.documentElement.style.setProperty('--panel-alpha', String(1 - (Number(prefs.transparency) || 0) / 100));
    document.documentElement.style.setProperty('--tab-alpha', String(1 - (Number(prefs.tab_transparency) || 0) / 100));
    document.body.classList.toggle('has-transparency', Number(prefs.transparency) > 0 || Number(prefs.tab_transparency) > 0);
    applyColorScheme();

    const dark = document.documentElement.dataset.theme === 'dark';
    const toggle = $('#toggle-theme');
    toggle.setAttribute('aria-pressed', String(dark));
    toggle.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
    toggle.title = toggle.getAttribute('aria-label');
    $('use', toggle).setAttribute('href', dark ? '#i-sun' : '#i-moon');
    try {
      localStorage.setItem('multiTagger.theme', prefs.theme);
      localStorage.setItem('multiTagger.color', prefs.color);
      localStorage.setItem('multiTagger.customColor', prefs.custom_color || '');
    } catch { /* Preferences still live in the desktop file. */ }

    $$('input[name=theme]').forEach(el => { el.checked = el.value === prefs.theme; });
    $$('input[name=tab_layout]').forEach(el => { el.checked = el.value === tabLayout; });
    const defaultTab = $('#default-tab');
    if (defaultTab) {
      if (!defaultTab.options.length) {
        defaultTab.innerHTML = PAGES.map(item => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.label)}</option>`).join('') + '<option value="first">First tab in my order</option>';
      }
      defaultTab.value = prefs.default_tab === 'first' || PAGES.some(item => item.id === prefs.default_tab) ? prefs.default_tab : 'pixai';
    }
    const layoutEditing = $('#layout-editing');
    if (layoutEditing) layoutEditing.checked = prefs.layout_editing !== false;
    const tipsEnabled = $('#tips-enabled');
    if (tipsEnabled) tipsEnabled.checked = prefs.tips !== false;

    $('#motion-select').value = prefs.motion;
    $('#tag-model').value = prefs.wd_model;
    $('#tag-model-2').value = prefs.wd_model2 || 'None';
    setRange('tag-general', prefs.wd_general);
    setRange('tag-character', prefs.wd_character);
    $('#tag-general-mcut').checked = !!prefs.wd_general_mcut;
    $('#tag-character-mcut').checked = !!prefs.wd_character_mcut;
    $('#tag-merge').checked = !!prefs.wd_merge;
    $('#tag-prepend').value = prefs.wd_prepend || '';
    $('#tag-append').value = prefs.wd_append || '';
    $('#tag-style').value = prefs.wd_style;
    $('#tag-auto').checked = !!prefs.wd_auto;
    $('#pixai-model').value = prefs.pixai_model;
    setRange('pixai-general', prefs.pixai_general);
    setRange('pixai-character', prefs.pixai_character);
    $('#pixai-style').value = prefs.pixai_style;
    $('#pixai-auto').checked = !!prefs.pixai_auto;
    $('#caption-model').value = prefs.caption_model;
    $('#caption-prompt').value = prefs.caption_prompt;
    $('#caption-request').value = prefs.caption_request || '';
    autoGrow($('#caption-request'));
    $('#caption-temperature').value = prefs.caption_temperature;
    $('#caption-temperature-value').textContent = Number(prefs.caption_temperature).toFixed(2);
    $('#caption-tokens').value = prefs.caption_tokens;
    $('#caption-tokens-value').textContent = String(prefs.caption_tokens);
    noteCaptionModel();

    const groundQuantize = $('#ground-quantize');
    if (groundQuantize) groundQuantize.value = prefs.ground_quantize || 'auto';
    const groundEdge = $('#ground-edge');
    if (groundEdge) groundEdge.value = String(prefs.ground_edge || 1024);
    const groundTokens = $('#ground-tokens');
    if (groundTokens) {
      groundTokens.value = prefs.ground_tokens || 1024;
      $('#ground-tokens-value').textContent = String(prefs.ground_tokens || 1024);
    }
    const groundRecaption = $('#ground-recaption');
    if (groundRecaption) groundRecaption.checked = !!prefs.ground_recaption;
    applyGroundToggles();
    noteGroundModel();

    const clothesModel = $('#clothes-model');
    if (clothesModel && prefs.clothes_model) clothesModel.value = prefs.clothes_model;
    const clothesBackground = $('#clothes-background');
    if (clothesBackground) clothesBackground.value = prefs.clothes_background || 'transparent';
    const clothesEdge = $('#clothes-edge');
    if (clothesEdge) {
      clothesEdge.value = prefs.clothes_edge || 1600;
      const label = $('#clothes-edge-value');
      if (label) label.textContent = `${clothesEdge.value} px`;
    }
    noteClothesModel();

    applyUpscalePreferences();

    const wallpaperFit = $('#wallpaper-fit');
    if (wallpaperFit) wallpaperFit.value = prefs.wallpaper_fit || 'cover';
    const blur = $('#wallpaper-blur');
    if (blur) {
      blur.value = prefs.wallpaper_blur ?? 0;
      $('#wallpaper-blur-value').textContent = String(prefs.wallpaper_blur ?? 0);
    }
    const dim = $('#wallpaper-dim');
    if (dim) {
      dim.value = prefs.wallpaper_dim ?? 20;
      $('#wallpaper-dim-value').textContent = String(prefs.wallpaper_dim ?? 20);
    }
    const autoColor = $('#wallpaper-auto-color');
    if (autoColor) autoColor.checked = !!prefs.wallpaper_auto_color;

    const transparency = $('#transparency');
    if (transparency) {
      transparency.value = prefs.transparency ?? 0;
      $('#transparency-value').textContent = String(prefs.transparency ?? 0);
    }
    const tabTransparency = $('#tab-transparency');
    if (tabTransparency) {
      tabTransparency.value = prefs.tab_transparency ?? 0;
      $('#tab-transparency-value').textContent = String(prefs.tab_transparency ?? 0);
    }

    const serverEnabled = $('#server-enabled');
    if (serverEnabled) serverEnabled.checked = !!prefs.server;
    const serverPort = $('#server-port');
    if (serverPort && document.activeElement !== serverPort) serverPort.value = prefs.server_port || 8765;
    const browserOnly = $('#browser-only');
    if (browserOnly) browserOnly.checked = !!prefs.browser_only;
    const openBrowser = $('#open-browser');
    if (openBrowser) openBrowser.checked = prefs.open_browser !== false;

    $('#models-path').textContent = state.models_dir || '';
    updatePcInfo(state.gpu);
    updateServerInfo(state.server || {});
    updateWallpaperSettings();
    applyWallpaperStyles();
    noteModel();
    scheduleGrow();
  }

  function setRange(id, value) {
    const input = $('#' + id);
    if (!input) return;
    const shown = Number(value ?? input.value).toFixed(2);
    input.value = shown;
    const label = $('#' + id + '-value');
    if (label) label.textContent = shown;
  }

  function fillSelect(select, options, selectedValue) {
    if (!select) return;
    select.innerHTML = options.map(option => `<option value="${escapeHtml(option.id)}">${escapeHtml(option.label)}${option.ready ? ' · on this PC' : ''}</option>`).join('');
    if (selectedValue) select.value = selectedValue;
  }

  function fillModels() {
    fillSelect($('#tag-model'), state.wd_models, state.preferences.wd_model);
    fillSelect($('#tag-model-2'), [{id: 'None', label: 'None'}, ...state.wd_models], state.preferences.wd_model2 || 'None');
    fillSelect($('#pixai-model'), state.pixai_models, state.preferences.pixai_model);
    fillSelect($('#caption-model'), state.caption_models, state.preferences.caption_model);
    fillSelect($('#caption-prompt'), (state.caption_prompts || []).map(id => ({id, label: id})), state.preferences.caption_prompt);
    fillSelect($('#ground-quantize'), state.ground_modes || [], state.preferences.ground_quantize);
    fillSelect($('#ground-edge'), (state.ground_edges || [1024]).map(edge => ({id: String(edge), label: `${edge} px`})), String(state.preferences.ground_edge || 1024));
    fillSelect($('#clothes-model'), state.clothes_models || [], state.preferences.clothes_model);
    fillSelect($('#upscale-model'), state.upscale_models || [], state.preferences.upscale_model);
    const presets = state.upscale_presets || [];
    const presetHost = $('#upscale-presets');
    if (presetHost) {
      presetHost.innerHTML = presets.map(preset => `<button type="button" class="upscale-preset" data-upscale-preset="${escapeHtml(preset.id)}" title="${escapeHtml(preset.detail || '')}"><b>${escapeHtml(preset.label)}</b><small>×${escapeHtml(preset.scale)} · C${escapeHtml(preset.creativity)}</small></button>`).join('');
    }
    const wfPresets = $('#wf-presets');
    if (wfPresets) {
      wfPresets.innerHTML = presets.map(preset => `<button type="button" data-wf-preset="${escapeHtml(preset.id)}" title="${escapeHtml(preset.detail || '')}">${escapeHtml(preset.label)}</button>`).join('');
    }
    const styles = (state.styles || []).map(style => `<option value="${escapeHtml(style)}">${escapeHtml(style)}</option>`).join('');
    $('#tag-style').innerHTML = styles;
    $('#pixai-style').innerHTML = styles;
    $('#color-options').innerHTML = colors.map(([id, label, swatch]) => `<label><input type="radio" name="color" value="${id}"><span><i class="swatch" style="--swatch:${swatch}"></i>${escapeHtml(label)}</span></label>`).join('');
  }

  function noteModel() {
    if (!state) return;
    const chosen = state.wd_models.find(model => model.id === $('#tag-model').value);
    $('#tag-model-note').textContent = chosen?.ready
      ? 'Model downloaded successfully.'
      : 'The first Start downloads this model into the models folder.';
  }

  function noteCaptionModel() {
    const chosen = (state?.caption_models || []).find(model => model.id === $('#caption-model').value);
    $('#caption-model-note').textContent = chosen?.ready
      ? 'This model is already in the models folder.'
      : 'The first Caption all downloads this model.';
  }

  function noteGroundModel() {
    const note = $('#ground-model-note');
    if (!note) return;
    const model = (state?.ground_models || [])[0];
    note.textContent = model?.ready
      ? `Already in ${model.folder || 'models'}. Float16 needs about 4.3 GB of VRAM.`
      : 'The first run downloads about 4.5 GB. Float16 needs about 4.3 GB of VRAM.';
  }

  function noteClothesModel() {
    const note = $('#clothes-model-note');
    if (!note) return;
    const chosen = (state?.clothes_models || []).find(model => model.id === $('#clothes-model')?.value);
    note.textContent = chosen?.ready
      ? 'This model is already in the models folder.'
      : 'The first Segment all downloads this model into the models folder.';
  }

  function upscaleScale() {
    const checked = $('#upscale-scale [aria-checked="true"]');
    return Number(checked?.dataset.scale || 2);
  }

  function setUpscaleScale(scale, save = false) {
    const value = [1, 2, 4].includes(Number(scale)) ? Number(scale) : 2;
    $$('#upscale-scale [data-scale]').forEach(button => {
      button.setAttribute('aria-checked', String(Number(button.dataset.scale) === value));
    });
    updateUpscaleHints();
    if (save) savePref('upscale_scale', value);
  }

  function updateUpscaleHints() {
    const scale = upscaleScale();
    const creativity = Number($('#upscale-creativity')?.value || 4);
    const names = ['Faithful', 'Faithful', 'Gentle', 'Gentle', 'Balanced', 'Detail', 'Detail', 'Inventive', 'Inventive'];
    const timesteps = {1: [0.005, 0.01, 0.015, 0.02, 0.025, 0.035, 0.05, 0.07, 0.10], 2: [0.07, 0.086, 0.118, 0.134, 0.15, 0.18, 0.21, 0.27, 0.30], 4: [0.17, 0.1885, 0.207, 0.2255, 0.244, 0.278, 0.312, 0.346, 0.38]};
    const value = $('#upscale-creativity-value');
    if (value) value.textContent = String(creativity);
    const name = $('#upscale-creativity-name');
    if (name) name.textContent = names[creativity] || 'Balanced';
    const timestep = $('#upscale-timestep');
    if (timestep) timestep.textContent = `Flow timestep t = ${(timesteps[scale]?.[creativity] ?? 0).toString()}`;
    const item = galleries.upscale.find(entry => entry.id === selected.upscale);
    const hint = $('#upscale-scale-hint');
    if (hint) {
      const overlapForTiles = Number($('#upscale-overlap')?.value || 0.25);
      const tile = Math.max(1, Math.floor(1024 / scale));
      const stride = Math.max(1, Math.floor(tile * (1 - overlapForTiles)));
      const estimateTiles = (width, height) => {
        const cols = 1 + Math.ceil(Math.max(0, width - tile) / stride);
        const rows = 1 + Math.ceil(Math.max(0, height - tile) / stride);
        return Math.max(1, cols * rows);
      };
      if (item?.width && item?.height) {
        const limit = Number($('#upscale-max-side')?.value || 8192);
        let width = item.width * scale;
        let height = item.height * scale;
        let capNote = '';
        if (Math.max(width, height) > limit) {
          const ratio = limit / Math.max(width, height);
          width = Math.round(width * ratio);
          height = Math.round(height * ratio);
          capNote = `, capped at ${limit} px`;
        }
        // The pipeline pads to the 1024 output tile, so estimate on the capped input.
        const inputWidth = Math.max(1, Math.round(width / scale));
        const inputHeight = Math.max(1, Math.round(height / scale));
        const tiles = estimateTiles(inputWidth, inputHeight);
        hint.textContent = `${item.width} × ${item.height} → ${width} × ${height} px${capNote} · ${tiles} tile${tiles === 1 ? '' : 's'}`;
      } else {
        hint.textContent = scale === 1 ? 'Keeps the original size and restores detail.' : `The output is ${scale} times wider and taller.`;
      }
    }
    const overlap = Number($('#upscale-overlap')?.value || 0.25);
    const polish = Number($('#upscale-polish')?.value || 0);
    const quality = Number($('#upscale-quality')?.value || 95);
    const overlapValue = $('#upscale-overlap-value');
    if (overlapValue) overlapValue.textContent = `${Math.round(overlap * 100)}%`;
    const polishValue = $('#upscale-polish-value');
    if (polishValue) polishValue.textContent = String(polish);
    const qualityValue = $('#upscale-quality-value');
    if (qualityValue) qualityValue.textContent = String(quality);
    const format = $('#upscale-format')?.value || 'png';
    const qualityField = $('#upscale-quality')?.closest('.field');
    if (qualityField) qualityField.hidden = format === 'png';
    const qualityInput = $('#upscale-quality');
    if (qualityInput) qualityInput.disabled = format === 'png';
  }

  function applyUpscalePreferences() {
    if (!state) return;
    const prefs = state.preferences;
    const model = $('#upscale-model');
    if (model) model.value = prefs.upscale_model || 'kandinsky-imagesr-2.0-q8';
    setUpscaleScale(prefs.upscale_scale ?? 2);
    const creativity = $('#upscale-creativity');
    if (creativity) creativity.value = prefs.upscale_creativity ?? 4;
    const overlap = $('#upscale-overlap');
    if (overlap) overlap.value = prefs.upscale_overlap ?? 0.25;
    const batch = $('#upscale-tile-batch');
    if (batch) batch.value = String(prefs.upscale_tile_batch ?? 1);
    const polish = $('#upscale-polish');
    if (polish) polish.value = prefs.upscale_polish ?? 0;
    if (Number(polish?.value || 0) > 0) upscaleState.lastPolish = Number(polish.value);
    const format = $('#upscale-format');
    if (format) format.value = prefs.upscale_format || 'png';
    const quality = $('#upscale-quality');
    if (quality) quality.value = prefs.upscale_quality ?? 95;
    const maxSide = $('#upscale-max-side');
    if (maxSide) maxSide.value = String(prefs.upscale_max_side ?? 8192);
    upscaleState.view = prefs.upscale_view === 'workflow' ? 'workflow' : 'studio';
    setUpscaleView(upscaleState.view, false);
    noteUpscaleModel();
    updateUpscaleHints();
    updateUpscaleMemory();
  }

  function noteUpscaleModel() {
    const note = $('#upscale-model-note');
    if (!note) return;
    const chosen = (state?.upscale_models || []).find(model => model.id === $('#upscale-model')?.value);
    note.textContent = chosen?.ready
      ? 'The Q8_0 transformer and VAE are already in the models folder.'
      : 'The first run downloads 4.2 GB into the models folder.';
  }

  function updateUpscaleMemory() {
    const host = $('#upscale-memory-text');
    if (!host) return;
    const gpu = state?.gpu || {};
    const model = (state?.upscale_models || [])[0];
    const vram = Number(gpu.vram_total || 0);
    const total = vram > 100 ? vram / 1024 : vram;
    if (!model?.ready) {
      host.textContent = 'The first run downloads 4.2 GB; ×2 at 1024 px tiles is the safe starting point.';
    } else if (total) {
      host.textContent = `${total.toFixed(1)} GB of VRAM detected · Q8_0 weights use 4.4 GB · tiles are 1024 px.`;
    } else {
      host.textContent = 'Q8_0 weights use 4.4 GB · 1024 px tiles · CPU fallback when CUDA is unavailable.';
    }
  }

  function applyUpscalePreset(id, save = true) {
    const preset = (state?.upscale_presets || []).find(item => item.id === id);
    if (!preset) return;
    setUpscaleScale(preset.scale, false);
    const creativity = $('#upscale-creativity');
    if (creativity) creativity.value = preset.creativity;
    const polish = $('#upscale-polish');
    if (polish) polish.value = preset.polish;
    updateUpscaleHints();
    if (save) {
      savePref('upscale_scale', preset.scale);
      savePref('upscale_creativity', preset.creativity);
      savePref('upscale_polish', preset.polish);
    }
  }

  function resetUpscaleRecipe() {
    applyUpscalePreset('balanced');
    const overlap = $('#upscale-overlap');
    if (overlap) overlap.value = 0.25;
    const batch = $('#upscale-tile-batch');
    if (batch) batch.value = '1';
    const format = $('#upscale-format');
    if (format) format.value = 'png';
    const quality = $('#upscale-quality');
    if (quality) quality.value = 95;
    const maxSide = $('#upscale-max-side');
    if (maxSide) maxSide.value = '8192';
    updateUpscaleHints();
    savePref('upscale_overlap', Number(overlap?.value || 0.25));
    savePref('upscale_tile_batch', Number(batch?.value || 1));
    savePref('upscale_format', format?.value || 'png');
    savePref('upscale_quality', Number(quality?.value || 95));
    savePref('upscale_max_side', Number(maxSide?.value || 8192));
    toast('Recipe reset.');
  }

  function applyGroundToggles() {
    const prefs = state?.preferences || {};
    [['boxes', '#ground-boxes', prefs.ground_boxes !== false], ['labels', '#ground-labels', prefs.ground_labels !== false]].forEach(([kind, id, on]) => {
      const button = $(id);
      if (button) button.setAttribute('aria-pressed', String(on));
      document.body.classList.toggle(kind === 'boxes' ? 'ground-hide-boxes' : 'ground-hide-labels', !on);
    });
  }

  function setGroundToggle(kind) {
    const id = kind === 'boxes' ? '#ground-boxes' : '#ground-labels';
    const button = $(id);
    if (!button) return;
    const value = button.getAttribute('aria-pressed') !== 'true';
    button.setAttribute('aria-pressed', String(value));
    document.body.classList.toggle(kind === 'boxes' ? 'ground-hide-boxes' : 'ground-hide-labels', !value);
    savePref(kind === 'boxes' ? 'ground_boxes' : 'ground_labels', value);
  }

  // ------------------------------------------------------------------ tabs
  function suppressClick() {
    tabDragged = true;
    setTimeout(() => { tabDragged = false; }, 450);
  }

  function chromeHidden() {
    const prefs = state?.preferences || {};
    const legacy = !!prefs.sidebars_hidden;
    return {
      left: prefs.left_hidden === undefined ? legacy : !!prefs.left_hidden,
      right: prefs.right_hidden === undefined ? legacy : !!prefs.right_hidden,
      tabbar: prefs.tabbar_hidden === undefined ? legacy : !!prefs.tabbar_hidden,
    };
  }

  function chromeName(part) {
    if (part === 'tabbar') return 'tab bar';
    if (part === 'right') return 'right sidebar';
    return 'left sidebar';
  }

  function updateChromeToggle() {
    const hidden = chromeHidden();
    $$('[data-toggle-chrome]').forEach(button => {
      const part = button.dataset.toggleChrome;
      if (!part) return;
      const label = `${hidden[part] ? 'Show' : 'Hide'} ${chromeName(part)}`;
      button.setAttribute('aria-pressed', String(hidden[part]));
      button.setAttribute('aria-label', label);
      button.title = label;
    });
    const wide = window.innerWidth > 760;
    const relevant = {
      left: wide && tabLayout() !== 'horizontal',
      right: wide,
      tabbar: tabLayout() === 'horizontal' || !wide,
    };
    $$('[data-reveal-chrome]').forEach(button => {
      const part = button.dataset.revealChrome;
      if (!part) return;
      button.hidden = !hidden[part] || !relevant[part];
      const label = `Show ${chromeName(part)}`;
      button.setAttribute('aria-label', label);
      button.title = label;
    });
  }

  function toggleChromePart(part) {
    if (!state || !['left', 'right', 'tabbar'].includes(part)) return;
    const key = `${part}_hidden`;
    const next = !chromeHidden()[part];
    state.preferences[key] = next;
    state.preferences.sidebars_hidden = !!(state.preferences.left_hidden && state.preferences.right_hidden && state.preferences.tabbar_hidden);
    applyPreferences();
    renderTabs();
    savePref(key, next);
    toast(`${chromeName(part)[0].toUpperCase()}${chromeName(part).slice(1)} ${next ? 'hidden' : 'shown'}.`);
  }

  function toggleChrome() {
    if (!state) return;
    const hidden = chromeHidden();
    const next = !(hidden.left && hidden.right && hidden.tabbar);
    ['left_hidden', 'right_hidden', 'tabbar_hidden'].forEach(key => { state.preferences[key] = next; });
    state.preferences.sidebars_hidden = next;
    applyPreferences();
    renderTabs();
    ['left_hidden', 'right_hidden', 'tabbar_hidden'].forEach(key => savePref(key, next));
  }

  function tabLayout() {
    return state?.preferences?.tab_layout === 'horizontal' || document.documentElement.dataset.tabs === 'horizontal'
      ? 'horizontal'
      : 'vertical';
  }

  function rightRailOpen() {
    if (!state) return false;
    if (chromeHidden().right) return false;
    if (window.innerWidth <= 760) return false;
    // The right rail is a permanent drop target in both layouts. In vertical
    // mode it stays visible next to the left sidebar.
    return true;
  }

  function mergeTabOrder(full, subset) {
    const wanted = new Set(subset);
    let index = 0;
    return full.map(id => wanted.has(id) ? (subset[index++] || id) : id);
  }

  function stepPage(direction) {
    const order = normalizeTabOrder();
    const index = order.indexOf(page);
    if (index < 0) return;
    const next = order[index + direction];
    if (next) changePage(next);
  }

  function focusCurrentTab() {
    const selectedTab = $(`.top-tabs .nav-item[data-page="${page}"]`);
    const scroller = selectedTab?.closest('.top-tabs');
    if (!selectedTab || !scroller) return;
    const tabBox = selectedTab.getBoundingClientRect();
    const bar = scroller.getBoundingClientRect();
    if (tabBox.left < bar.left) scroller.scrollLeft += tabBox.left - bar.left - 8;
    else if (tabBox.right > bar.right) scroller.scrollLeft += tabBox.right - bar.right + 8;
  }

  function moveTabTo(button) {
    if (!button || !state) return;
    const id = button.dataset.tabMove;
    const target = button.dataset.tabMoveTo;
    if (!id) return;
    const label = PAGE_LABELS[id] || 'Tab';
    if (target === 'right') {
      const right = normalizeRightTabs();
      const revealRight = chromeHidden().right;
      if (right.includes(id) && !revealRight) return;
      if (!right.includes(id)) right.push(id);
      if (revealRight) {
        state.preferences.right_hidden = false;
        state.preferences.sidebars_hidden = !!(state.preferences.left_hidden && state.preferences.right_hidden && state.preferences.tabbar_hidden);
        applyPreferences();
        savePref('right_hidden', false).then(() => savePref('right_tabs', right));
      } else {
        savePref('right_tabs', right);
      }
      toast(`${label} moved to the right sidebar.`);
      return;
    }
    const nextRight = normalizeRightTabs().filter(item => item !== id);
    const main = normalizeTabOrder().filter(item => item !== id);
    main.push(id);
    savePref('tab_order', main).then(() => savePref('right_tabs', nextRight));
    toast(`${label} moved to the main tabs.`);
  }

  function renderTabs() {
    if (!state) return;
    const showRight = rightRailOpen();
    document.body.classList.toggle('has-right-tabs', showRight);
    const rightIds = showRight ? normalizeRightTabs() : [];
    const order = normalizeTabOrder().filter(id => !rightIds.includes(id));
    const canMove = window.innerWidth > 760;
    const tabHtml = (id, inRight = false) => {
      const info = PAGES.find(item => item.id === id);
      if (!info) return '';
      const current = id === page;
      const moveLabel = inRight ? `Move ${info.label} to the main tabs` : `Move ${info.label} to the right sidebar`;
      const move = canMove
        ? `<button type="button" class="tab-move" data-tab-move="${id}" data-tab-move-to="${inRight ? 'main' : 'right'}" aria-label="${escapeHtml(moveLabel)}" title="${escapeHtml(moveLabel)}"><svg class="icon"><use href="#i-${inRight ? 'left' : 'right'}"/></svg></button>`
        : '';
      return `<div class="tab-slot"><button type="button" class="nav-item${current ? ' selected' : ''}" data-page="${id}" role="tab" aria-selected="${current}"><svg class="icon"><use href="#${info.icon}"/></svg><span>${escapeHtml(info.label)}</span></button>${move}</div>`;
    };
    const html = order.map(id => tabHtml(id, false)).join('');
    const side = $('#side-tabs');
    const top = $('#top-tabs');
    if (side) { side.innerHTML = html; bindTabDrag(side); }
    if (top) { top.innerHTML = html; bindTabDrag(top); }
    const right = $('#right-tabs');
    if (right) {
      right.innerHTML = rightIds.map(id => tabHtml(id, true)).join('');
      right.classList.toggle('is-empty', rightIds.length === 0);
      bindTabDrag(right);
    }
    const hint = $('#right-drop-hint');
    if (hint) hint.hidden = !showRight || rightIds.length > 0;
    focusCurrentTab();
  }

  function bindTabDrag(container) {
    if (!container) return;
    container.querySelectorAll('.nav-item').forEach(button => {
      button.addEventListener('pointerdown', event => {
        if (event.button !== 0) return;
        const slot = button.closest('.tab-slot') || button;
        const touch = event.pointerType === 'touch' || event.pointerType === 'pen';
        const startX = event.clientX;
        const startY = event.clientY;
        let lastX = startX;
        let lastY = startY;
        let dragging = false;
        let ready = !touch;
        let timer = 0;
        let finished = false;
        const startedInRight = container.id === 'right-tabs';
        const navs = [$('#side-tabs'), $('#top-tabs'), $('#right-tabs')].filter(Boolean);
        const navUnder = (x, y) => {
          const hit = document.elementFromPoint(x, y);
          if (!hit) return null;
          const nav = hit.closest('#side-tabs, #top-tabs, #right-tabs');
          if (nav) return nav;
          if (hit.closest('#sidebar-right')) return $('#right-tabs');
          if (hit.closest('#sidebar-left')) return $('#side-tabs');
          if (hit.closest('.tab-strip')) return $('#top-tabs');
          return null;
        };
        const arm = () => {
          timer = 0;
          ready = true;
          button.classList.add('drag-ready');
          button.style.touchAction = 'none';
        };
        const move = ev => {
          lastX = ev.clientX;
          lastY = ev.clientY;
          const dx = lastX - startX;
          const dy = lastY - startY;
          if (!dragging) {
            if (!ready) {
              if (Math.hypot(dx, dy) >= 8 && timer) {
                clearTimeout(timer);
                timer = 0;
              }
              return;
            }
            if (Math.hypot(dx, dy) < 6) return;
            dragging = true;
            tabDragged = true;
            slot.classList.add('dragging');
            slot.style.pointerEvents = 'none';
            document.body.classList.add('tab-dragging');
            const hint = $('#right-drop-hint');
            if (hint) hint.hidden = false;
          }
          ev.preventDefault();
          const nav = navUnder(ev.clientX, ev.clientY);
          const active = nav && nav !== slot.parentElement;
          navs.forEach(item => item.classList.toggle('drop-target', !!active && item === nav));
          if (!nav) return;
          const hit = document.elementFromPoint(ev.clientX, ev.clientY);
          const target = hit?.closest('.nav-item');
          const targetSlot = target?.closest('.tab-slot') || target;
          if (targetSlot && targetSlot !== slot && targetSlot.parentElement === nav) {
            const rect = targetSlot.getBoundingClientRect();
            const targetStyle = getComputedStyle(nav);
            const vertical = targetStyle.display === 'grid' || targetStyle.flexDirection.includes('column');
            const after = vertical ? ev.clientY > rect.top + rect.height / 2 : ev.clientX > rect.left + rect.width / 2;
            if (after) targetSlot.after(slot); else targetSlot.before(slot);
          } else if (slot.parentElement !== nav) {
            nav.append(slot);
          }
        };
        const end = ev => {
          if (finished) return;
          finished = true;
          if (timer) clearTimeout(timer);
          document.removeEventListener('pointermove', move);
          document.removeEventListener('pointerup', end);
          document.removeEventListener('pointercancel', end);
          button.classList.remove('dragging', 'drag-ready');
          slot.classList.remove('dragging');
          slot.style.pointerEvents = '';
          button.style.touchAction = '';
          document.body.classList.remove('tab-dragging');
          navs.forEach(item => item.classList.remove('drop-target'));
          const point = ev?.type === 'pointercancel' ? {x: lastX, y: lastY} : {x: ev?.clientX ?? lastX, y: ev?.clientY ?? lastY};
          const dx = point.x - startX;
          const dy = point.y - startY;
          if (dragging) {
            suppressClick();
            const finalNav = slot.parentElement?.closest?.('#side-tabs, #top-tabs, #right-tabs') || slot.parentElement;
            if (finalNav?.id === 'right-tabs') {
              const nextRight = [...finalNav.querySelectorAll('.nav-item')].map(el => el.dataset.page);
              savePref('right_tabs', nextRight);
            } else if (finalNav && (finalNav.id === 'side-tabs' || finalNav.id === 'top-tabs')) {
              const nextMain = [...finalNav.querySelectorAll('.nav-item')].map(el => el.dataset.page);
              const nextOrder = mergeTabOrder(normalizeTabOrder(), nextMain);
              const nextRight = normalizeRightTabs().filter(item => item !== button.dataset.page);
              if (startedInRight || nextRight.length !== normalizeRightTabs().length) {
                savePref('tab_order', nextOrder).then(() => savePref('right_tabs', nextRight));
              } else {
                savePref('tab_order', nextOrder);
              }
            }
            const hint = $('#right-drop-hint');
            if (hint) hint.hidden = !rightRailOpen() || normalizeRightTabs().length > 0;
            return;
          }
          // A finger swipe switches tabs. Holding a tab, then dragging, is what reorders it.
          // pointercancel still counts: mobile browsers cancel the gesture instead of scrolling it.
          if (touch && Math.abs(dx) >= 36 && Math.abs(dx) > Math.abs(dy) * 1.1) {
            suppressClick();
            stepPage(dx < 0 ? 1 : -1);
          }
        };
        if (touch) timer = setTimeout(arm, 550);
        document.addEventListener('pointermove', move);
        document.addEventListener('pointerup', end);
        document.addEventListener('pointercancel', end);
      });
    });
  }

  function bindPageSwipe() {
    const root = $('#app-view');
    if (!root || root.dataset.swipeBound) return;
    root.dataset.swipeBound = '1';
    let tracking = null;
    const blocked = target => target.closest('input, textarea, select, a, .nav-item, .tab-move, .reveal-edge, .panel-tools, .panel-resize, .find-bar, dialog, .context-menu, .window-bar, .chrome-reveal, .chrome-hide, .tab-strip-actions, .wf-board, .wf-main, .wf-inspector, .upscale-viewer, .upscale-compare');
    const finish = event => {
      if (!tracking || event.pointerId !== tracking.id) return;
      const start = tracking;
      tracking = null;
      const x = event.type === 'pointercancel' ? start.lastX : event.clientX;
      const y = event.type === 'pointercancel' ? start.lastY : event.clientY;
      const dx = x - start.x;
      const dy = y - start.y;
      if (Date.now() - start.t > 1100) return;
      if (Math.abs(dx) < 52 || Math.abs(dx) < Math.abs(dy) * 1.55) return;
      suppressClick();
      stepPage(dx < 0 ? 1 : -1);
    };
    root.addEventListener('pointerdown', event => {
      if (event.pointerType === 'mouse' || event.isPrimary === false) return;
      if (document.querySelector('dialog[open]')) return;
      if (blocked(event.target)) return;
      tracking = {id: event.pointerId, x: event.clientX, y: event.clientY, lastX: event.clientX, lastY: event.clientY, t: Date.now()};
    });
    root.addEventListener('pointermove', event => {
      if (!tracking || event.pointerId !== tracking.id) return;
      tracking.lastX = event.clientX;
      tracking.lastY = event.clientY;
    }, {passive: true});
    document.addEventListener('pointerup', finish);
    document.addEventListener('pointercancel', finish);
  }

  function changePage(next, initial = false) {
    if (!PAGES.some(item => item.id === next)) return;
    page = next;
    $$('.page').forEach(el => { el.hidden = el.id !== `page-${next}`; });
    $$('[data-page]').forEach(el => {
      const current = el.dataset.page === next;
      el.classList.toggle('selected', current);
      el.setAttribute('aria-selected', String(current));
      if (current) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
    document.body.dataset.activePage = next;
    const workspace = $('.workspace');
    if (workspace) workspace.scrollTop = 0;
    $$('.page').forEach(el => { el.scrollTop = 0; });
    $$('.work-scroll').forEach(el => { el.scrollTop = 0; });
    scheduleGrow();
    animatePageMotion(next, initial);
    if (!initial) {
      showTip();
      scheduleTips();
    }
    if (next === 'settings') refreshGpu();
    if (next === 'history' && !historyState.loaded) loadHistory(true);
    if (next === 'upscale') {
      setUpscaleView(upscaleState.view, false);
      updateUpscaleHints();
      requestAnimationFrame(() => {
        if (upscaleState.view === 'workflow') {
          renderWorkflow();
          drawWorkflowEdges();
        } else {
          layoutWorkGrid('upscale');
        }
      });
    }
    focusCurrentTab();
  }

  // ----------------------------------------------------------------- panels
  function layoutEditing() {
    return state?.preferences?.layout_editing !== false;
  }

  function pageOf(element) {
    return element.closest('.page')?.id.replace('page-', '') || '';
  }

  // Panels are packed into two independent columns.  CSS columns were fragile
  // with per-panel heights and column-span, so placement is computed per panel
  // and written as an absolute position inside a sized container instead.
  const PANEL_GAP = 16;

  function layoutWorkGrid(pageId) {
    const page = $(`#page-${pageId}`);
    const grid = page?.querySelector('.work-grid');
    if (!grid || page.hidden) return;
    const width = grid.clientWidth;
    if (!width) return;
    const single = window.matchMedia('(max-width: 980px)').matches;
    const mode = single ? 'single' : 'wide';
    if (grid.dataset.masonryMode && grid.dataset.masonryMode !== mode) {
      grid.querySelectorAll(':scope > .panel[data-panel]').forEach(panel => { delete panel.dataset.masonryCol; });
    }
    grid.dataset.masonryMode = mode;
    const columnWidth = single ? width : Math.max(1, Math.floor((width - PANEL_GAP) / 2));
    const panels = [...grid.querySelectorAll(':scope > .panel[data-panel]')].filter(panel => !panel.hidden);
    grid.classList.add('is-masonry');
    const plan = panels.map(panel => {
      const wide = single || panel.dataset.span === '2';
      panel.style.width = `${wide ? width : columnWidth}px`;
      return {panel, wide, height: panel.offsetHeight};
    }).filter(item => item.height > 0);
    if (!plan.length) {
      grid.style.height = '';
      grid.classList.remove('is-masonry');
      grid.querySelectorAll(':scope > .panel[data-panel]').forEach(panel => {
        panel.style.top = '';
        panel.style.left = '';
        panel.style.width = '';
      });
      return;
    }
    const next = [0, 0];
    plan.forEach(({panel, wide, height}) => {
      const span = height + PANEL_GAP;
      if (wide) {
        const top = Math.max(next[0], next[1]);
        panel.style.left = '0px';
        panel.style.top = `${top}px`;
        next[0] = top + span;
        next[1] = top + span;
        return;
      }
      let stored = Number(panel.dataset.masonryCol);
      if (stored !== 1 && stored !== 2) {
        stored = next[0] <= next[1] ? 1 : 2;
        panel.dataset.masonryCol = String(stored);
      }
      const top = next[stored - 1];
      panel.style.left = `${stored === 1 ? 0 : columnWidth + PANEL_GAP}px`;
      panel.style.top = `${top}px`;
      next[stored - 1] = top + span;
    });
    grid.style.height = `${Math.max(0, Math.max(next[0], next[1]) - PANEL_GAP)}px`;
  }

  function repackColumnsAfter(panel) {
    delete panel.dataset.masonryCol;
    for (let el = panel.nextElementSibling; el; el = el.nextElementSibling) {
      if (el.matches?.('.panel[data-panel]')) delete el.dataset.masonryCol;
    }
  }

  function repackWorkGrid(pageId) {
    const grid = $(`#page-${pageId} .work-grid`);
    if (!grid) return;
    grid.querySelectorAll(':scope > .panel[data-panel]').forEach(panel => { delete panel.dataset.masonryCol; });
  }

  function layoutAllVisibleWorkGrids() {
    PAGES.forEach(info => layoutWorkGrid(info.id));
  }

  function schedulePanelLayout(pageId = '') {
    if (pageId) panelLayoutPages.add(pageId);
    else PAGES.forEach(info => panelLayoutPages.add(info.id));
    if (panelLayoutFrame) return;
    panelLayoutFrame = requestAnimationFrame(() => {
      panelLayoutFrame = 0;
      const pages = [...panelLayoutPages];
      panelLayoutPages.clear();
      pages.forEach(layoutWorkGrid);
    });
  }

  function initPanelObserver() {
    if (panelObserver || typeof ResizeObserver === 'undefined') return;
    panelObserver = new ResizeObserver(entries => {
      const pages = new Set();
      entries.forEach(entry => {
        const panel = entry.target;
        if (!panel.isConnected) return;
        const pageId = pageOf(panel);
        if (!pageId || $(`#page-${pageId}`)?.hidden) return;
        pages.add(pageId);
      });
      pages.forEach(schedulePanelLayout);
    });
  }

  function capturePanelDefaults() {
    layoutDefaults = {};
    PAGES.forEach(info => {
      const grid = $(`#page-${info.id} .work-grid`);
      if (!grid) return;
      layoutDefaults[info.id] = [...grid.querySelectorAll(':scope > .panel[data-panel]')].map(panel => panel.dataset.panel);
    });
  }

  function updatePanelTools(panel) {
    const pinned = panel.classList.contains('pinned');
    const pin = panel.querySelector('[data-panel-pin]');
    if (pin) {
      pin.classList.toggle('active', pinned);
      const label = pinned ? 'Unpin panel' : 'Pin panel in place';
      pin.title = label;
      pin.setAttribute('aria-label', label);
      pin.setAttribute('aria-pressed', String(pinned));
    }
    const span = panel.querySelector('[data-panel-span]');
    if (span) {
      span.classList.toggle('active', panel.dataset.span === '2');
      span.title = panel.dataset.span === '2' ? 'Make narrow' : 'Make wide';
    }
  }

  function panelTitle(panel) {
    const heading = panel.querySelector('.panel-head h2') || panel.querySelector(':scope > h2');
    const text = heading?.textContent?.trim();
    return text || PANEL_FALLBACK_TITLES[panel.dataset.panel] || 'Panel';
  }

  function updatePanelCollapse(panel) {
    const collapsed = panel.classList.contains('collapsed');
    panel.dataset.panelTitle = panelTitle(panel);
    const button = panel.querySelector(':scope > .panel-collapse');
    if (!button) return;
    const label = collapsed ? 'Expand panel' : 'Collapse panel';
    button.setAttribute('aria-expanded', String(!collapsed));
    button.setAttribute('aria-label', label);
    button.title = label;
    const use = button.querySelector('use');
    if (use) use.setAttribute('href', collapsed ? '#i-down' : '#i-up');
  }

  function togglePanelCollapse(panel) {
    const collapsed = !panel.classList.contains('collapsed');
    panel.classList.toggle('collapsed', collapsed);
    updatePanelCollapse(panel);
    if (!collapsed) requestAnimationFrame(() => growAll(panel));
    schedulePanelLayout(pageOf(panel));
    savePanelLayout(pageOf(panel));
  }

  function initPanels() {
    initPanelObserver();
    $$('.work-grid').forEach(grid => panelObserver?.observe(grid));
    $$('.panel[data-panel]').forEach(panel => {
      panelObserver?.observe(panel);
      if (!panel.querySelector(':scope > .panel-tools')) {
        const tools = document.createElement('div');
        tools.className = 'panel-tools';
        tools.innerHTML = `<button type="button" class="panel-tool" data-panel-grip title="Drag panel" aria-label="Drag panel"><svg class="icon"><use href="#i-grip"/></svg></button><button type="button" class="panel-tool" data-panel-pin title="Pin panel in place" aria-label="Pin panel"><svg class="icon"><use href="#i-pin"/></svg></button><button type="button" class="panel-tool" data-panel-span title="Make wide" aria-label="Toggle wide"><svg class="icon"><use href="#i-expand"/></svg></button>`;
        panel.prepend(tools);
      }
      if (!panel.querySelector(':scope > .panel-resize')) {
        const handle = document.createElement('div');
        handle.className = 'panel-resize';
        handle.dataset.panelResize = '';
        panel.append(handle);
      }
      if (!panel.querySelector(':scope > .panel-collapse')) {
        const collapse = document.createElement('button');
        collapse.type = 'button';
        collapse.className = 'panel-collapse';
        collapse.dataset.panelCollapse = '';
        collapse.innerHTML = '<svg class="icon"><use href="#i-up"/></svg>';
        collapse.addEventListener('click', () => togglePanelCollapse(panel));
        panel.append(collapse);
      }
      const grip = panel.querySelector('[data-panel-grip]');
      if (grip) grip.addEventListener('pointerdown', event => startPanelDrag(panel, event));
      const pin = panel.querySelector('[data-panel-pin]');
      if (pin) pin.addEventListener('click', () => togglePin(panel));
      const span = panel.querySelector('[data-panel-span]');
      if (span) span.addEventListener('click', () => toggleSpan(panel));
      const handle = panel.querySelector('[data-panel-resize]');
      if (handle) handle.addEventListener('pointerdown', event => startPanelResize(panel, event));
      updatePanelTools(panel);
      updatePanelCollapse(panel);
    });
    schedulePanelLayout();
  }

  function readPanelLayout(pageId) {
    const grid = $(`#page-${pageId} .work-grid`);
    if (!grid) return {order: [], span: {}, height: {}, pinned: [], collapsed: []};
    const order = [...grid.querySelectorAll(':scope > .panel[data-panel]')].map(panel => panel.dataset.panel);
    const span = {};
    const height = {};
    const pinned = [];
    const collapsed = [];
    order.forEach(id => {
      const panel = grid.querySelector(`[data-panel="${id}"]`);
      if (!panel) return;
      if (panel.dataset.span === '2') span[id] = 2;
      const pixels = parseInt(panel.style.height, 10);
      if (Number.isFinite(pixels) && pixels > 0) height[id] = pixels;
      if (panel.classList.contains('pinned')) pinned.push(id);
      if (panel.classList.contains('collapsed')) collapsed.push(id);
    });
    return {order, span, height, pinned, collapsed};
  }

  function schedulePanelSave() {
    if (!state) return;
    clearTimeout(panelSaveTimer);
    panelSaveTimer = setTimeout(() => {
      const next = {...(state.preferences.panel_layout || {})};
      PAGES.forEach(info => {
        if ($(`#page-${info.id} .work-grid`)) next[info.id] = readPanelLayout(info.id);
      });
      savePref('panel_layout', next);
    }, 180);
  }

  function savePanelLayout() {
    schedulePanelSave();
    return Promise.resolve();
  }

  function applyPanelLayout() {
    if (!state) return;
    const all = state.preferences.panel_layout || {};
    PAGES.forEach(info => {
      const grid = $(`#page-${info.id} .work-grid`);
      if (!grid) return;
      const layout = all[info.id];
      if (!layout) {
        const defaults = layoutDefaults[info.id] || [];
        const panels = new Map([...grid.querySelectorAll(':scope > .panel[data-panel]')].map(panel => [panel.dataset.panel, panel]));
        defaults.forEach(id => { const panel = panels.get(id); if (panel) grid.append(panel); });
        return;
      }
      const panels = new Map([...grid.querySelectorAll(':scope > .panel[data-panel]')].map(panel => [panel.dataset.panel, panel]));
      (layout.order || []).forEach(id => { const panel = panels.get(id); if (panel) grid.append(panel); });
      panels.forEach((panel, id) => {
        panel.dataset.span = String(layout.span?.[id] || 1);
        panel.style.height = layout.height?.[id] ? `${layout.height[id]}px` : '';
        panel.classList.toggle('sized', !!layout.height?.[id]);
        panel.classList.toggle('pinned', (layout.pinned || []).includes(id));
        panel.classList.toggle('collapsed', (layout.collapsed || []).includes(id));
        updatePanelTools(panel);
        updatePanelCollapse(panel);
      });
    });
    PAGES.forEach(info => repackWorkGrid(info.id));
    schedulePanelLayout();
  }

  function resetPanelDom(pageId) {
    const grid = $(`#page-${pageId} .work-grid`);
    if (!grid) return;
    const panels = new Map([...grid.querySelectorAll(':scope > .panel[data-panel]')].map(panel => [panel.dataset.panel, panel]));
    (layoutDefaults[pageId] || []).forEach(id => {
      const panel = panels.get(id);
      if (!panel) return;
      grid.append(panel);
      panel.style.height = '';
      panel.dataset.span = '1';
      delete panel.dataset.masonryCol;
      panel.style.gridColumn = '';
      panel.style.gridRow = '';
      panel.classList.remove('pinned', 'sized', 'collapsed');
      updatePanelTools(panel);
      updatePanelCollapse(panel);
    });
    schedulePanelLayout(pageId);
  }

  function resetPanelLayout(pageId) {
    resetPanelDom(pageId);
    savePanelLayout(pageId);
    toast('Layout reset.');
  }

  function requestReset(button, action) {
    if (!button) { action(); return; }
    if (button.dataset.confirmReset === '1') {
      clearTimeout(resetConfirmTimers.get(button));
      button.dataset.confirmReset = '';
      button.classList.remove('confirming');
      action();
      return;
    }
    button.dataset.confirmReset = '1';
    button.classList.add('confirming');
    clearTimeout(resetConfirmTimers.get(button));
    resetConfirmTimers.set(button, setTimeout(() => {
      button.dataset.confirmReset = '';
      button.classList.remove('confirming');
    }, 3200));
    toast('Click again to reset the layout.');
  }

  function resetAllLayouts() {
    PAGES.forEach(info => resetPanelDom(info.id));
    schedulePanelSave();
    toast('Every layout is back to default.');
  }

  function pinnedPanelAnchors(grid) {
    const anchors = new Map();
    [...grid.querySelectorAll(':scope > .panel[data-panel]')].forEach((panel, index) => {
      if (panel.classList.contains('pinned')) anchors.set(panel, index);
    });
    return anchors;
  }

  function holdPinnedPanels(grid, anchors) {
    if (!anchors.size) return;
    const panels = [...grid.querySelectorAll(':scope > .panel[data-panel]')];
    const pinned = new Set(anchors.keys());
    const others = panels.filter(panel => !pinned.has(panel));
    const slots = new Array(panels.length);
    let next = 0;
    for (let index = 0; index < panels.length; index += 1) {
      let held = null;
      for (const [panel, slot] of anchors) {
        if (slot === index) { held = panel; break; }
      }
      slots[index] = held || others[next++];
    }
    const ordered = slots.filter(Boolean);
    const current = panels.map(panel => panel.dataset.panel).join('|');
    const wanted = ordered.map(panel => panel.dataset.panel).join('|');
    if (current !== wanted) ordered.forEach(panel => grid.append(panel));
  }

  function togglePin(panel) {
    if (!layoutEditing()) return;
    panel.classList.toggle('pinned');
    updatePanelTools(panel);
    savePanelLayout(pageOf(panel));
    toast(panel.classList.contains('pinned') ? 'Panel pinned in place.' : 'Panel unpinned.');
  }

  function toggleSpan(panel) {
    if (!layoutEditing()) return;
    panel.dataset.span = panel.dataset.span === '2' ? '1' : '2';
    repackColumnsAfter(panel);
    updatePanelTools(panel);
    schedulePanelLayout(pageOf(panel));
    savePanelLayout(pageOf(panel));
  }

  function startPanelDrag(panel, event) {
    if (!layoutEditing() || event.button !== 0) return;
    if (panel.classList.contains('pinned')) { toast('Unpin this panel before moving it.'); return; }
    event.preventDefault();
    const grid = panel.parentElement;
    const pageId = pageOf(panel);
    const anchors = pinnedPanelAnchors(grid);
    let moved = false;
    panel.classList.add('dragging');
    panel.style.pointerEvents = 'none';
    document.body.classList.add('panel-dragging');
    const scroller = panel.closest('.work-scroll') || panel.closest('.page');
    const move = ev => {
      moved = true;
      if (scroller) {
        const rect = scroller.getBoundingClientRect();
        if (ev.clientY < rect.top + 44) scroller.scrollTop -= 14;
        else if (ev.clientY > rect.bottom - 44) scroller.scrollTop += 14;
      }
      const target = document.elementFromPoint(ev.clientX, ev.clientY)?.closest('.panel[data-panel]');
      if (target && target.parentElement === grid && target !== panel) {
        const rect = target.getBoundingClientRect();
        if (ev.clientY > rect.top + rect.height / 2) target.after(panel);
        else target.before(panel);
        holdPinnedPanels(grid, anchors);
        repackWorkGrid(pageId);
        schedulePanelLayout(pageId);
      }
    };
    const end = () => {
      document.removeEventListener('pointermove', move);
      document.removeEventListener('pointerup', end);
      document.removeEventListener('pointercancel', end);
      panel.classList.remove('dragging');
      panel.style.pointerEvents = '';
      document.body.classList.remove('panel-dragging');
      if (pageId) schedulePanelLayout(pageId);
      if (moved && pageId) savePanelLayout(pageId);
    };
    document.addEventListener('pointermove', move);
    document.addEventListener('pointerup', end, {once: true});
    document.addEventListener('pointercancel', end, {once: true});
  }

  function startPanelResize(panel, event) {
    if (!layoutEditing() || event.button !== 0) return;
    if (panel.classList.contains('pinned')) { toast('Unpin this panel before resizing it.'); return; }
    event.preventDefault();
    const pageId = pageOf(panel);
    const startY = event.clientY;
    const startHeight = panel.getBoundingClientRect().height;
    let moved = false;
    panel.classList.add('resizing');
    const move = ev => {
      moved = true;
      const height = Math.max(120, Math.min(2400, Math.round(startHeight + ev.clientY - startY)));
      panel.style.height = `${height}px`;
      panel.classList.add('sized');
      schedulePanelLayout(pageId);
    };
    const end = () => {
      document.removeEventListener('pointermove', move);
      document.removeEventListener('pointerup', end);
      document.removeEventListener('pointercancel', end);
      panel.classList.remove('resizing');
      if (pageId) schedulePanelLayout(pageId);
      if (moved && pageId) savePanelLayout(pageId);
    };
    document.addEventListener('pointermove', move);
    document.addEventListener('pointerup', end, {once: true});
    document.addEventListener('pointercancel', end, {once: true});
  }

  function openPanelMenu(panel, x, y) {
    if (!layoutEditing()) return;
    menuPanel = panel;
    const menu = $('#panel-menu');
    if (!menu) return;
    const pin = menu.querySelector('[data-menu="pin"]');
    if (pin) pin.textContent = panel.classList.contains('pinned') ? 'Unpin panel' : 'Pin panel in place';
    menu.hidden = false;
    const rect = menu.getBoundingClientRect();
    menu.style.left = `${Math.max(8, Math.min(x, innerWidth - rect.width - 8))}px`;
    menu.style.top = `${Math.max(8, Math.min(y, innerHeight - rect.height - 8))}px`;
  }

  function closePanelMenu() {
    menuPanel = null;
    const menu = $('#panel-menu');
    if (menu) menu.hidden = true;
  }

  function panelMenuAction(action) {
    const panel = menuPanel;
    if (!panel) return;
    const pageId = pageOf(panel);
    if (action === 'pin') {
      togglePin(panel);
      closePanelMenu();
      return;
    } else if (action === 'up' || action === 'down') {
      if (panel.classList.contains('pinned')) {
        toast('Unpin this panel before moving it.');
        closePanelMenu();
        return;
      }
      const sibling = action === 'up' ? panel.previousElementSibling : panel.nextElementSibling;
      if (sibling?.matches?.('.panel[data-panel]')) {
        if (sibling.classList.contains('pinned')) {
          toast('That panel is pinned in place.');
          closePanelMenu();
          return;
        }
        if (action === 'up') sibling.before(panel); else sibling.after(panel);
        repackWorkGrid(pageId);
        schedulePanelLayout(pageId);
        savePanelLayout(pageId);
      }
    } else if (action === 'span') {
      panel.dataset.span = panel.dataset.span === '2' ? '1' : '2';
      repackColumnsAfter(panel);
      updatePanelTools(panel);
      schedulePanelLayout(pageId);
      savePanelLayout(pageId);
    } else if (action === 'height') {
      panel.style.height = '';
      panel.classList.remove('sized');
      schedulePanelLayout(pageId);
      savePanelLayout(pageId);
    } else if (action === 'reset') {
      resetPanelLayout(pageId);
    }
    closePanelMenu();
  }

  // ------------------------------------------------------------------ tips
  function showTip(immediate = false) {
    const element = $('#' + page + '-tip');
    if (!element) return;
    if (state?.preferences?.tips === false) {
      element.textContent = element.dataset.default || '';
      element.classList.remove('tip-fade');
      return;
    }
    const specific = TIPS[page] || [];
    const pool = specific.length && Math.random() < 0.78 ? specific : TIPS.general;
    const text = pool[Math.floor(Math.random() * pool.length)] || element.dataset.default || '';
    if (immediate) {
      element.textContent = text;
      element.classList.remove('tip-fade');
      return;
    }
    element.classList.add('tip-fade');
    setTimeout(() => {
      element.textContent = text;
      element.classList.remove('tip-fade');
    }, 180);
  }

  function scheduleTips() {
    clearTimeout(tipTimer);
    if (!state?.preferences?.tips) return;
    tipTimer = setTimeout(() => {
      showTip();
      scheduleTips();
    }, 10000 + Math.random() * 10000);
  }

  function startTipRotation() {
    tipRotating = true;
    clearTimeout(tipTimer);
    if (state?.preferences?.tips === false) { restoreTips(); return; }
    showTip(true);
    scheduleTips();
  }

  function restoreTips() {
    tipRotating = false;
    clearTimeout(tipTimer);
    $$('[data-default]').forEach(element => { element.textContent = element.dataset.default || ''; element.classList.remove('tip-fade'); });
  }

  // ------------------------------------------------------------------- find
  function findOpen() {
    return !$('#find-bar')?.hidden;
  }

  function labelForField(field) {
    const block = field.closest('.output-block');
    if (block) return block.querySelector('h3')?.textContent || 'Output';
    const panel = field.closest('.panel');
    if (panel) return panel.querySelector('h2')?.textContent || 'Panel';
    return field.placeholder || 'Output';
  }

  function collectSearchDocs() {
    const docs = [];
    $$('.page').forEach(section => {
      const pageId = section.id.replace('page-', '');
      $$('textarea', section).forEach(field => {
        const text = field.value || '';
        if (!text.trim()) return;
        docs.push({page: pageId, field, label: labelForField(field), text});
      });
    });
    return docs;
  }

  function runFind(rawQuery) {
    findQuery = String(rawQuery || '');
    findMatches = [];
    findIndex = -1;
    const needle = findQuery.trim().toLowerCase();
    if (needle) {
      for (const doc of collectSearchDocs()) {
        const haystack = doc.text.toLowerCase();
        let start = haystack.indexOf(needle);
        while (start >= 0 && findMatches.length < 600) {
          findMatches.push({...doc, start, length: needle.length});
          start = haystack.indexOf(needle, start + Math.max(1, needle.length));
        }
      }
    }
    findIndex = findMatches.length ? 0 : -1;
    findVisited = false;
    renderFindResults();
    updateFindCount();
  }

  function renderFindResults() {
    const host = $('#find-results');
    if (!host) return;
    if (!findQuery.trim()) {
      host.innerHTML = '<p class="find-empty">Type a word to search every output and caption.</p>';
      return;
    }
    if (!findMatches.length) {
      host.innerHTML = '<p class="find-empty">No matches in the outputs or captions.</p>';
      return;
    }
    host.innerHTML = findMatches.slice(0, 40).map((match, index) => {
      const before = match.text.slice(Math.max(0, match.start - 32), match.start).replace(/\s+/g, ' ');
      const hit = match.text.slice(match.start, match.start + match.length);
      const after = match.text.slice(match.start + match.length, match.start + match.length + 48).replace(/\s+/g, ' ');
      return `<button type="button" class="find-result${index === findIndex ? ' active' : ''}" data-find-index="${index}"><span class="find-page">${escapeHtml(PAGE_LABELS[match.page] || match.page)}</span><span class="find-label">${escapeHtml(match.label)}</span><span class="find-snippet">${before}<mark>${escapeHtml(hit)}</mark>${after}</span></button>`;
    }).join('') + (findMatches.length > 40 ? `<p class="find-empty">${findMatches.length - 40} more matches. Narrow the search.</p>` : '');
  }

  function updateFindCount() {
    const count = $('#find-count');
    if (!count) return;
    count.textContent = findMatches.length ? `${findIndex + 1}/${findMatches.length}` : '0/0';
    $$('.find-result').forEach((row, index) => row.classList.toggle('active', index === findIndex));
  }

  function focusFind(index) {
    if (!findMatches.length) return;
    findVisited = true;
    findIndex = (index + findMatches.length) % findMatches.length;
    const match = findMatches[findIndex];
    if (match.page !== page) changePage(match.page, true);
    const field = match.field;
    requestAnimationFrame(() => {
      try {
        field.focus({preventScroll: true});
        field.setSelectionRange(match.start, match.start + match.length);
        field.scrollIntoView({block: 'center', behavior: reduced() ? 'auto' : 'smooth'});
      } catch { /* The field may have been re-rendered. */ }
      updateFindCount();
    });
  }

  function stepFind(delta) {
    if (!findMatches.length) return;
    if (!findVisited) {
      focusFind(findIndex);
      return;
    }
    focusFind(findIndex + delta);
  }

  function openFind() {
    const bar = $('#find-bar');
    if (!bar) return;
    bar.hidden = false;
    restoreFindPosition();
    document.body.classList.add('find-open');
    const input = $('#find-input');
    input.focus();
    input.select();
    if (input.value) runFind(input.value);
    else renderFindResults();
  }

  function closeFind() {
    const bar = $('#find-bar');
    if (!bar) return;
    bar.hidden = true;
    document.body.classList.remove('find-open');
    findMatches = [];
    findIndex = -1;
    findQuery = '';
  }

  function readFindPosition() {
    try {
      const raw = localStorage.getItem(FIND_POSITION_KEY);
      if (!raw) return null;
      const value = JSON.parse(raw);
      if (!Number.isFinite(value?.left) || !Number.isFinite(value?.top)) return null;
      return {left: Number(value.left), top: Number(value.top)};
    } catch {
      return null;
    }
  }

  function rememberFindPosition(left, top) {
    try { localStorage.setItem(FIND_POSITION_KEY, JSON.stringify({left, top})); } catch { /* The bar still moves for this session. */ }
  }

  function positionFindBar(left, top, persist = false) {
    const bar = $('#find-bar');
    if (!bar) return;
    const margin = 8;
    const width = bar.offsetWidth || bar.getBoundingClientRect().width || 320;
    const height = bar.offsetHeight || bar.getBoundingClientRect().height || 64;
    const maxLeft = Math.max(margin, window.innerWidth - width - margin);
    const maxTop = Math.max(margin, window.innerHeight - height - margin);
    const nextLeft = Math.round(Math.min(Math.max(margin, left), maxLeft));
    const nextTop = Math.round(Math.min(Math.max(margin, top), maxTop));
    bar.style.left = `${nextLeft}px`;
    bar.style.top = `${nextTop}px`;
    bar.style.right = 'auto';
    if (persist) rememberFindPosition(nextLeft, nextTop);
  }

  function restoreFindPosition() {
    const saved = readFindPosition();
    if (!saved) return;
    positionFindBar(saved.left, saved.top);
  }

  function startFindDrag(event) {
    if (event.button !== 0) return;
    if (event.target.closest('input, textarea, select, button, a')) return;
    const bar = $('#find-bar');
    if (!bar) return;
    const rect = bar.getBoundingClientRect();
    findDrag = {id: event.pointerId, offsetX: event.clientX - rect.left, offsetY: event.clientY - rect.top};
    bar.classList.add('dragging');
    document.body.classList.add('find-dragging');
    event.preventDefault();
  }

  function moveFindDrag(event) {
    if (!findDrag || event.pointerId !== findDrag.id) return;
    event.preventDefault();
    positionFindBar(event.clientX - findDrag.offsetX, event.clientY - findDrag.offsetY);
  }

  function endFindDrag(event) {
    if (!findDrag || (event && event.pointerId !== findDrag.id)) return;
    const bar = $('#find-bar');
    findDrag = null;
    bar?.classList.remove('dragging');
    document.body.classList.remove('find-dragging');
    if (!bar) return;
    const rect = bar.getBoundingClientRect();
    positionFindBar(rect.left, rect.top, true);
  }

  // --------------------------------------------------------------- GPU info
  function updatePcInfo(gpu) {
    if (!gpu) return;
    if (state) state.gpu = gpu;
    const used = Number(gpu.vram_used);
    const total = Number(gpu.vram_total);
    const hasVram = Number.isFinite(used) && Number.isFinite(total) && total > 0;
    const grid = $('#pc-grid');
    if (grid) {
      const rows = [
        ['GPU', gpu.name || 'Not detected'],
        ['VRAM', hasVram ? `${used} / ${total} MB` : '—'],
        ['CUDA', gpu.cuda_version || (gpu.cuda ? 'Available' : 'Not available')],
        ['Driver', gpu.driver || '—'],
        ['ONNX Runtime', gpu.ort_version || '—'],
        ['Providers', (gpu.providers || []).join(', ') || '—'],
        ['PyTorch', gpu.torch_version ? `${gpu.torch_version}${gpu.torch_cuda ? ` (CUDA ${gpu.torch_cuda})` : ''}` : 'Not loaded yet'],
        ['CPU', gpu.cpu || '—'],
        ['RAM', gpu.ram_gb ? `${gpu.ram_gb} GB` : '—'],
        ['OS', gpu.os || '—'],
        ['Python', gpu.python || '—'],
      ];
      grid.innerHTML = rows.map(([key, value]) => `<div><dt>${escapeHtml(key)}</dt><dd>${escapeHtml(value)}</dd></div>`).join('');
    }
    const bar = $('#vram-bar');
    const label = $('#vram-label');
    if (bar) bar.style.width = hasVram ? `${Math.min(100, used / total * 100)}%` : '0%';
    if (label) label.textContent = hasVram ? `${used} / ${total} MB` : '—';
    const note = $('#gpu-note');
    if (note && gpu.note) note.textContent = gpu.note;
    updateUpscaleMemory();
  }

  async function refreshGpu() {
    if (gpuBusy || !state) return;
    gpuBusy = true;
    try {
      const gpu = await call('refresh_gpu');
      updatePcInfo(gpu);
    } catch { /* The card can wait for the next poll. */ }
    finally { gpuBusy = false; }
  }

  function startGpuPolling() {
    setInterval(() => {
      if (document.hidden) return;
      refreshGpu();
    }, 8000);
  }

  // -------------------------------------------------------------- server UI
  function updateServerInfo(info) {
    if (info && state) state.server = info;
    if (!state) return;
    const current = state.server || {};
    const enabled = !!state.preferences.server;
    const toggle = $('#server-enabled');
    if (toggle) toggle.checked = enabled;
    const port = $('#server-port');
    if (port && document.activeElement !== port) port.value = state.preferences.server_port || 8765;
    const status = $('#server-status');
    if (status) {
      if (current.running) status.textContent = `Serving on port ${current.port}. Open the address below on another device.`;
      else if (enabled && current.error) status.textContent = `Could not start: ${current.error}`;
      else if (enabled) status.textContent = 'Starting…';
      else status.textContent = 'The server is off.';
    }
    const urls = $('#server-urls');
    if (urls) {
      urls.innerHTML = (current.urls || []).map(url => `<button type="button" class="server-url" data-copy-url="${escapeHtml(url)}" title="Copy this address"><svg class="icon"><use href="#i-wifi"/></svg><span>${escapeHtml(url)}</span><svg class="icon copy-mark"><use href="#i-copy"/></svg></button>`).join('');
    }
  }

  // -------------------------------------------------------------- galleries
  function renderGallery(which) {
    const host = $('#' + which + '-gallery');
    if (!host) return;
    const items = galleries[which] || [];
    host.innerHTML = items.map(item => `<button type="button" class="thumb${selected[which] === item.id ? ' selected' : ''}" data-id="${item.id}"><img src="${item.thumb}" alt="${escapeHtml(item.name)}"><span class="remove" data-remove="${item.id}" aria-label="Remove ${escapeHtml(item.name)}"><svg class="icon"><use href="#i-close"/></svg></span></button>`).join('');
    const count = $('#' + which + '-count');
    if (count) count.textContent = `${items.length} image${items.length === 1 ? '' : 's'}`;
  }

  function renderRating(which, rating, hasResult) {
    const host = $('#' + which + '-rating');
    if (!host) return;
    const entries = Object.entries(rating || {});
    host.innerHTML = entries.length ? entries.map(([name, score]) => {
      const width = Math.max(0, Math.min(100, Number(score) * 100));
      return `<div class="rating-row"><span>${escapeHtml(name)}</span><span class="rating-track"><i style="width:${width}%"></i></span><span>${Number(score).toFixed(2)}</span></div>`;
    }).join('') : `<p class="empty-note">${hasResult ? 'This model did not return rating scores.' : 'Rating appears here.'}</p>`;
  }

  function renderFields(which, fields) {
    const grid = $(`#page-${which} .work-grid`);
    if (!grid) return;
    const list = fields || [];
    const wanted = new Map(list.map(field => [String(field.id), field]));
    const panels = $$(`:scope > .panel[data-panel^="${which}-field-"]`, grid);
    panels.forEach(panel => {
      const id = panel.dataset.panel.slice(`${which}-field-`.length);
      const field = wanted.get(id);
      const head = panel.querySelector('.panel-head h2');
      if (head) head.textContent = field?.label || head.textContent || id;
      const area = panel.querySelector('textarea');
      if (area) {
        area.id = `${which}-field-${field?.id || id}`;
        area.rows = field?.rows || area.rows || 4;
        area.placeholder = field ? (field.placeholder || '') : 'Not returned for this image.';
        area.value = field?.value || '';
      }
      const copy = panel.querySelector('[data-copy]');
      if (copy && area) copy.dataset.copy = area.id;
      panel.hidden = false;
      updatePanelCollapse(panel);
    });
    requestAnimationFrame(() => growAll(grid));
  }

  function showResult(which, id) {
    if (which === 'upscale') { showUpscale(id); return; }
    if (which === 'caption') { showCaption(id); return; }
    selected[which] = id;
    renderGallery(which);
    const result = results[which][id];
    if (!result) {
      renderRating(which, {});
      renderFields(which, emptyFields(which));
      const prompt = $('#' + which + '-prompt');
      if (prompt) { prompt.value = ''; autoGrow(prompt); }
      return;
    }
    renderRating(which, result.rating, true);
    renderFields(which, result.fields);
    const prompt = $('#' + which + '-prompt');
    if (prompt) { prompt.value = result.prompt || ''; autoGrow(prompt); }
  }

  function showCaption(id) {
    selected.caption = id;
    renderGallery('caption');
    const result = results.caption[id];
    const box = $('#caption-output');
    if (box) { box.value = result?.text || ''; autoGrow(box); }
    const status = $('#caption-result-status');
    if (status) {
      if (result) {
        const model = (result.model || '').split('/').pop() || 'Captioner';
        status.textContent = `${model} · ${result.device || 'CPU'} · ${Number(result.seconds || 0).toFixed(1)}s`;
      } else {
        status.textContent = 'Choose an image, then caption it.';
      }
    }
  }

  // ------------------------------------------------------------- grounding
  function groundItem(id) {
    return galleries.ground.find(item => item.id === id) || null;
  }

  function groundInk(hex) {
    const value = parseInt(String(hex).replace('#', ''), 16);
    const r = (value >> 16) & 255;
    const g = (value >> 8) & 255;
    const b = value & 255;
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.64 ? '#141014' : '#ffffff';
  }

  function groundColor(index) {
    return GROUND_PALETTE[((index % GROUND_PALETTE.length) + GROUND_PALETTE.length) % GROUND_PALETTE.length];
  }

  function groundCaptionFor(id) {
    if (!id) return '';
    if (Object.prototype.hasOwnProperty.call(groundCaptions, id)) return groundCaptions[id];
    return groundItem(id)?.caption || '';
  }

  function groundOverlay(result) {
    const phrases = result?.phrases || [];
    if (!phrases.length) return '';
    const shapes = [];
    const labels = [];
    const placed = [];
    const place = (x, y, width) => {
      let top = y;
      for (let tries = 0; tries < 8; tries += 1) {
        const clash = placed.some(item => Math.abs(item.y - top) < 3.6 && x < item.x + item.w && x + width > item.x);
        if (!clash) break;
        top += 3.6;
      }
      const clamped = Math.min(96, top);
      placed.push({x, y: clamped, w: width});
      return clamped;
    };
    phrases.forEach((phrase, index) => {
      const color = groundColor(index);
      (phrase.boxes || []).forEach(box => {
        const [x1, y1, x2, y2] = box;
        shapes.push(`<rect data-phrase="${index}" x="${x1}" y="${y1}" width="${Math.max(1, x2 - x1)}" height="${Math.max(1, y2 - y1)}" rx="3" fill="${color}" fill-opacity="0.07" stroke="${color}" stroke-width="1.5" vector-effect="non-scaling-stroke"></rect>`);
      });
      const first = (phrase.boxes || [])[0];
      if (!first) return;
      const flip = first[0] > 620;
      const x = flip ? first[2] / 10 : first[0] / 10;
      const width = Math.min(46, 2 + String(phrase.text || '').length * 1.25);
      const anchorX = flip ? x - width : x;
      const high = first[1] >= 40;
      const top = Math.max(0.4, place(anchorX, high ? (first[1] / 10 - 3.2) : (first[1] / 10 + 0.4), width));
      labels.push(`<span class="ground-label" data-phrase="${index}" style="--phrase:${color};--ink:${groundInk(color)};left:${x}%;top:${top}%;${flip ? 'transform:translateX(-100%);' : ''}" title="${escapeHtml(phrase.text)}">${escapeHtml(phrase.text)}</span>`);
    });
    if (!shapes.length) return '';
    return `<svg class="ground-boxes" viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true">${shapes.join('')}</svg><div class="ground-labels">${labels.join('')}</div>`;
  }

  function renderGroundStage(id) {
    const host = $('#ground-stage');
    if (!host) return;
    const item = groundItem(id);
    const result = results.ground[id];
    const note = $('#ground-stage-note');
    if (!item) {
      host.classList.add('image-missing');
      host.innerHTML = '<p class="empty-note">Add an image, write its caption, then ground it.</p>';
      if (note) note.textContent = 'Boxes are drawn on a 0 to 1000 scale, the way the model answers.';
      return;
    }
    host.classList.remove('image-missing');
    const size = item.width && item.height ? `${item.width} × ${item.height}` : '';
    const facts = [item.name, size].filter(Boolean).join(' · ');
    host.innerHTML = `<div class="ground-frame"><img src="${item.thumb}" alt="${escapeHtml(item.name)}" draggable="false">${groundOverlay(result)}</div>`;
    if (note) {
      const boxes = result ? (result.phrases || []).reduce((sum, phrase) => sum + (phrase.boxes || []).length, 0) : 0;
      note.textContent = result
        ? `${facts} · ${result.phrases?.length || 0} phrases · ${boxes} boxes · ${result.device || 'GPU'}${result.seconds ? ` · ${Number(result.seconds).toFixed(1)}s` : ''}`
        : `${facts} · not grounded yet`;
    }
    call('preview', 'ground', item.id).then(payload => {
      if (selected.ground !== item.id || !payload?.ok) return;
      const image = $('#ground-stage img');
      if (image) image.src = payload.url;
      if (note && payload.width) {
        note.textContent = note.textContent.replace(/^[^·]+·[^·]+·/, `${payload.name || item.name} · ${payload.width} × ${payload.height} ·`);
      }
    }).catch(() => { /* The thumbnail is still there. */ });
  }

  function renderGroundWords(id) {
    const host = $('#ground-words');
    const count = $('#ground-word-count');
    if (!host) return;
    const result = results.ground[id];
    const copy = $('#ground-copy-words');
    if (!result || !(result.words || []).length) {
      host.innerHTML = '<p class="empty-note">The caption appears here, word by word, once an image is grounded.</p>';
      if (count) count.textContent = '';
      if (copy) copy.disabled = true;
      return;
    }
    const owner = new Map();
    (result.phrases || []).forEach((phrase, index) => {
      for (let word = phrase.first; word <= phrase.last; word += 1) {
        if (!owner.has(word)) owner.set(word, index);
      }
    });
    host.innerHTML = result.words.map((word, index) => {
      const phrase = owner.has(index) ? owner.get(index) : null;
      if (phrase === null) return `<span class="ground-word plain">${escapeHtml(word)}</span>`;
      const color = groundColor(phrase);
      return `<button type="button" class="ground-word" data-phrase="${phrase}" style="--phrase:${color};--ink:${groundInk(color)}">${escapeHtml(word)}</button>`;
    }).join(' ');
    const boxes = (result.phrases || []).reduce((sum, phrase) => sum + (phrase.boxes || []).length, 0);
    if (count) count.textContent = `${result.phrases?.length || 0} phrase${result.phrases?.length === 1 ? '' : 's'} · ${boxes} box${boxes === 1 ? '' : 'es'}`;
    if (copy) copy.disabled = !(result.phrases || []).length;
    setGroundHot(groundPinned);
  }

  function setGroundHot(index) {
    const wanted = Number(index);
    $$('#ground-stage [data-phrase], #ground-words [data-phrase]').forEach(element => {
      element.classList.toggle('is-hot', Number(element.dataset.phrase) === wanted);
    });
  }

  function groundPhraseList(id) {
    const result = results.ground[id];
    if (!result) return '';
    return (result.phrases || []).map(phrase => {
      const boxes = (phrase.boxes || []).map(box => `[${box.join(', ')}]`).join(' ');
      return `${phrase.text}: ${boxes}`;
    }).join('\n');
  }

  function showGround(id) {
    selected.ground = id;
    if (groundPinned !== -1 && !results.ground[id]) groundPinned = -1;
    renderGallery('ground');
    const box = $('#ground-caption-text');
    if (box && document.activeElement !== box) {
      box.value = groundCaptionFor(id);
      autoGrow(box);
    }
    const note = $('#ground-caption-note');
    if (note) {
      const result = results.ground[id];
      note.textContent = result
        ? `Grounded with ${(result.model || 'the grounding model').split('/').pop()} · ${result.device || 'GPU'}. Edits are used the next time you ground it.`
        : 'Edits stay with the image for this session. Boxes are written to the output folder.';
    }
    renderGroundStage(id);
    renderGroundWords(id);
    $('#ground-write').disabled = !id;
    $('#ground-one').disabled = !id;
  }

  async function writeGroundCaption() {
    const id = selected.ground;
    if (!id) return toast('Pick an image first.', true);
    if (runningPage) return toast('Wait for the current run to finish.', true);
    const button = $('#ground-write');
    const started = Date.now();
    if (button) { button.disabled = true; button.dataset.busy = '1'; }
    try {
      const response = await call('ground_caption', id);
      if (!response?.ok) toast(response?.error || 'Could not write a caption.', true);
    } catch (error) {
      toast(error.message, true);
    } finally {
      const wait = Math.max(0, 400 - (Date.now() - started));
      setTimeout(() => {
        if (button) { button.disabled = false; delete button.dataset.busy; }
      }, wait);
    }
  }

  // --------------------------------------------------------------- clothing
  function clothesModels() {
    return state?.clothes_models || [];
  }

  function clothesSpec(key) {
    const list = clothesModels();
    return list.find(model => model.id === key) || list[0] || null;
  }

  function clothesModelKey() {
    return $('#clothes-model')?.value || '';
  }

  function clothesResult(id) {
    return id ? results.clothes[id] || null : null;
  }

  function clothesPercent(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return '—';
    if (number < 0.05) return '<0.1%';
    return `${number.toFixed(1)}%`;
  }

  function clothesSelectionFor(key) {
    const spec = clothesSpec(key);
    if (!spec) return [];
    const valid = new Set((spec.categories || []).map(category => category.id));
    const saved = clothesSelection[key];
    const source = Array.isArray(saved) ? saved : (spec.defaults || []);
    return source.filter(name => valid.has(name));
  }

  function setClothesSelection(key, names) {
    clothesSelection[key] = [...names];
    savePref('clothes_selection', {...clothesSelection});
  }

  function loadClothesSelection() {
    const saved = state?.preferences?.clothes_selection || {};
    Object.entries(saved).forEach(([key, names]) => {
      if (Array.isArray(names)) clothesSelection[key] = names.filter(name => typeof name === 'string');
    });
  }

  function renderClothesCategories(id) {
    const host = $('#clothes-categories');
    if (!host) return;
    const key = clothesModelKey();
    const spec = clothesSpec(key);
    if (!spec) {
      host.innerHTML = '';
      return;
    }
    const result = clothesResult(id);
    const stats = result && result.model === key
      ? Object.fromEntries((result.categories || []).map(row => [row.name, row]))
      : {};
    const detected = new Set(result && result.model === key ? (result.detected || []) : []);
    const chosen = new Set(clothesSelectionFor(key));
    host.innerHTML = (spec.categories || []).map(category => {
      const stat = stats[category.id];
      const percent = stat ? Number(stat.percent) : null;
      const kept = chosen.has(category.id);
      return `<label class="clothes-cat${detected.has(category.id) ? ' is-detected' : ''}" style="--cat:${escapeHtml(category.color)}"><input type="checkbox" data-clothes-cat="${escapeHtml(category.id)}" aria-label="${escapeHtml(category.label)}${category.body ? ', body part' : ''}"${kept ? ' checked' : ''}><span class="check-box" aria-hidden="true"></span><span class="clothes-cat-name" title="${escapeHtml(category.label)}">${escapeHtml(category.label)}${category.body ? '<span class="clothes-cat-tag" aria-hidden="true">body</span>' : ''}</span><span class="clothes-cat-track"${percent === null ? ' hidden' : ''}><i style="width:${Math.max(0, Math.min(100, percent || 0))}%"></i></span><span class="clothes-cat-pct">${percent === null ? '—' : clothesPercent(percent)}</span></label>`;
    }).join('');
    const count = $('#clothes-cat-count');
    if (count) count.textContent = `${chosen.size} of ${(spec.categories || []).length} ticked`;
    const note = $('#clothes-cat-note');
    if (note) {
      if (result && result.model !== key) {
        note.textContent = `The result above came from ${clothesSpec(result.model)?.label || result.model}. These ticks are for ${spec.label}; press Segment all to re-run.`;
      } else if (!chosen.size) {
        note.textContent = 'Nothing ticked, so nothing is kept. Press Detected to fill the clothing it found.';
      } else {
        note.textContent = 'Everything that is not ticked becomes transparent. Percentages are from the selected result.';
      }
    }
  }

  function renderClothesLegend(id) {
    const host = $('#clothes-legend');
    if (!host) return;
    const result = clothesResult(id);
    if (!result) {
      host.innerHTML = '';
      return;
    }
    const kept = new Set(result.kept || []);
    const spec = clothesSpec(result.model);
    const short = String(spec?.label || result.model_label || result.model || '').replace(/\s*\(.*\)$/, '');
    const stale = result.model !== clothesModelKey();
    const source = `<span class="clothes-legend-source${stale ? ' is-stale' : ''}">${escapeHtml(stale ? `From ${short}` : short)}</span>`;
    host.innerHTML = source + (result.categories || []).map(row => `<span class="clothes-legend-chip${kept.has(row.name) ? ' is-kept' : ''}" style="--cat:${escapeHtml(row.color)}"><i></i>${escapeHtml(row.name)} <b>${clothesPercent(row.percent)}</b></span>`).join('');
  }

  function renderClothesStage(id) {
    const host = $('#clothes-stage');
    if (!host) return;
    const item = id ? galleries.clothes.find(entry => entry.id === id) : null;
    const note = $('#clothes-stage-note');
    const token = ++clothesRenderToken;
    renderClothesLegend(id);
    if (!item) {
      host.classList.remove('is-busy');
      host.innerHTML = '<p class="empty-note">Add a photo, pick the clothing, then press Segment all.</p>';
      if (note) note.textContent = 'The cut-out keeps the ticked categories; everything else goes transparent.';
      return;
    }
    const result = clothesResult(id);
    if (!result) {
      host.classList.remove('is-busy');
      host.innerHTML = `<div class="clothes-frame"><img src="${item.thumb}" alt="${escapeHtml(item.name)}" draggable="false"></div>`;
      if (note) note.textContent = `${item.name}${item.width && item.height ? ` · ${item.width} × ${item.height}` : ''} · not segmented yet`;
      call('preview', 'clothes', id).then(payload => {
        if (token !== clothesRenderToken || selected.clothes !== id || !payload?.ok) return;
        const image = $('#clothes-stage img');
        if (image) image.src = payload.url;
      }).catch(() => { /* The thumbnail is still there. */ });
      return;
    }
    const categories = clothesSelectionFor(result.model);
    const background = $('#clothes-background')?.value || 'transparent';
    host.classList.add('is-busy');
    call('clothes_render', id, categories, background, clothesView).then(payload => {
      if (token !== clothesRenderToken || selected.clothes !== id) return;
      host.classList.remove('is-busy');
      if (!payload?.ok) {
        host.innerHTML = `<p class="empty-note">${escapeHtml(payload?.error || 'Could not render this cut-out.')}</p>`;
        if (note) note.textContent = payload?.error || '';
        return;
      }
      const current = results.clothes[id];
      if (current) {
        current.categories = payload.stats || current.categories || [];
        current.stats = current.categories;
        current.kept = payload.kept || [];
        current.selected = payload.selected || [];
        current.empty = !!payload.empty;
      }
      host.innerHTML = `<div class="clothes-frame"><img src="${payload.url}" alt="${escapeHtml(item.name)} · ${payload.view}" draggable="false"></div>`;
      const kept = (payload.kept || []).join(', ');
      const selectedNames = payload.selected || [];
      const outcome = !selectedNames.length
        ? 'nothing ticked — the cut-out is empty'
        : payload.empty
          ? 'none of the ticked categories were found — the cut-out is empty'
          : `kept ${kept || 'nothing'}`;
      if (note) {
        const facts = [
          item.name,
          payload.model_label || result.model_label || result.model,
          outcome,
          payload.device || result.device || 'CPU',
        ];
        if (payload.seconds) facts.push(`${Number(payload.seconds).toFixed(2)}s`);
        if (payload.width && payload.height) facts.push(`${payload.width} × ${payload.height}`);
        note.textContent = facts.filter(Boolean).join(' · ');
      }
      renderClothesLegend(id);
    }).catch(error => {
      if (token !== clothesRenderToken) return;
      host.classList.remove('is-busy');
      if (note) note.textContent = error.message;
      toast(error.message, true);
    });
  }

  function showClothes(id) {
    selected.clothes = id;
    renderGallery('clothes');
    renderClothesCategories(id);
    renderClothesStage(id);
  }

  function resetClothesDock() {
    if (runningPage && runningPage !== 'clothes') return;
    setRunning('clothes', false, 'Ready when you are.');
    const detail = $('#clothes-status-detail');
    if (detail) detail.textContent = 'Add human photos, then segment them.';
    const save = $('#clothes-save');
    if (save) save.disabled = true;
    const bar = $('#clothes-progress i');
    if (bar) bar.style.width = '0%';
  }

  function setClothesView(view) {
    if (!['cutout', 'mask', 'overlay'].includes(view)) return;
    clothesView = view;
    $$('#clothes-views [data-clothes-view]').forEach(button => {
      button.setAttribute('aria-selected', String(button.dataset.clothesView === view));
    });
    renderClothesStage(selected.clothes);
  }

  function scheduleClothesRender() {
    clearTimeout(clothesRenderTimer);
    clothesRenderTimer = setTimeout(() => renderClothesStage(selected.clothes), 160);
  }

  function pickClothes(kind) {
    const key = clothesModelKey();
    const spec = clothesSpec(key);
    if (!spec) return;
    const result = clothesResult(selected.clothes);
    let names = [];
    if (kind === 'none') {
      names = [];
    } else if (kind === 'all') {
      names = (spec.categories || []).map(category => category.id);
    } else if (kind === 'clothing') {
      names = (spec.categories || []).filter(category => category.clothing).map(category => category.id);
    } else {
      if (!result) return toast('Segment an image first.', true);
      if (result.model !== key) return toast('That result came from another model. Switch to it or run this one.', true);
      names = result.detected || [];
      if (!names.length) return toast('The parser found no clothing in this photo.', true);
    }
    setClothesSelection(key, names);
    renderClothesCategories(selected.clothes);
    if (!result || result.model === key) scheduleClothesRender();
  }

  // ------------------------------------------------------------ metadata view
  function galleryKey(host) {
    return host === 'meta' ? 'comfy' : host;
  }

  async function jsonFor(page, id, which) {
    const key = `${page}:${id}:${which}`;
    if (jsonCache.has(key)) return jsonCache.get(key);
    const payload = await call('comfy_json', page, id, which);
    const text = payload?.ok ? String(payload.text || '') : String(payload?.error || 'Nothing to show.');
    if (payload?.ok) jsonCache.set(key, text);
    return text;
  }

  function metaEmpty(message = 'Load a ComfyUI image to see its graph.') {
    comfyNodes = [];
    ['#meta-glance', '#meta-sampling'].forEach(name => {
      const host = $(name);
      if (host) host.innerHTML = `<div class="comfy-empty-row">${escapeHtml(message)}</div>`;
    });
    ['#meta-models', '#meta-loras'].forEach(name => {
      const host = $(name);
      if (host) host.innerHTML = `<p class="empty-note">${escapeHtml(message)}</p>`;
    });
    ['#meta-positive', '#meta-negative', '#meta-json'].forEach(name => {
      const box = $(name);
      if (box) { box.value = ''; autoGrow(box); }
    });
    ['#meta-node-count', '#meta-lora-count', '#meta-json-count', '#meta-prompt-source'].forEach(name => {
      const label = $(name);
      if (label) label.textContent = '';
    });
    const note = $('#meta-sampling-note');
    if (note) note.textContent = '';
    const host = $('#meta-nodes');
    if (host) host.innerHTML = `<p class="empty-note">${escapeHtml(message)}</p>`;
    const badge = $('#meta-badge');
    if (badge) { badge.hidden = true; badge.textContent = ''; badge.removeAttribute('data-format'); }
  }

  function renderMetaBadge(brief) {
    const badge = $('#meta-badge');
    if (!badge) return;
    if (!brief || !brief.format_label || brief.format === 'none') {
      badge.hidden = true;
      badge.textContent = '';
      badge.removeAttribute('data-format');
      return;
    }
    badge.hidden = false;
    badge.textContent = brief.format_label;
    badge.dataset.format = brief.format || '';
    badge.title = `${brief.nodes || 0} nodes · ${brief.links || 0} links · ${brief.executed || 0} executed`;
  }

  function renderMetaStage(id) {
    const host = $('#meta-stage');
    if (!host) return;
    const item = id ? galleries.comfy.find(entry => entry.id === id) : null;
    const note = $('#meta-stage-note');
    if (!item) {
      host.classList.add('image-missing');
      host.innerHTML = '<p class="empty-note">Pick an image to review it here.</p>';
      if (note) note.textContent = '';
      return;
    }
    host.classList.remove('image-missing');
    host.innerHTML = `<img src="${item.thumb}" alt="${escapeHtml(item.name)}">`;
    if (note) {
      const size = item.width && item.height ? `${item.width} × ${item.height}` : '';
      note.textContent = [item.name, size, formatBytes(item.bytes)].filter(Boolean).join(' · ');
    }
    call('preview', 'comfy', item.id).then(payload => {
      if (selected.comfy !== item.id || !payload?.ok) return;
      const image = $('#meta-stage img');
      if (image) image.src = payload.url;
    }).catch(() => { /* The thumbnail is still there. */ });
  }

  function renderKv(host, rows) {
    if (!host) return;
    if (!rows?.length) {
      host.innerHTML = '<div class="comfy-empty-row">Nothing recorded for this image.</div>';
      return;
    }
    host.innerHTML = rows.map(row => {
      const value = String(row.value ?? '');
      const copy = value ? `<button type="button" class="icon-button copy-value" data-copy-value="${escapeHtml(`${row.label}: ${value}`)}" title="Copy ${escapeHtml(row.label)}" aria-label="Copy ${escapeHtml(row.label)}"><svg class="icon"><use href="#i-copy"/></svg></button>` : '<span></span>';
      return `<div data-origin="${escapeHtml(row.origin || '')}"><dt>${escapeHtml(row.label)}</dt><dd>${escapeHtml(value)}</dd>${copy}</div>`;
    }).join('');
  }

  function renderModelRows(rows) {
    const host = $('#meta-models');
    if (!host) return;
    if (!rows?.length) {
      host.innerHTML = '<p class="empty-note">This graph has no model loaders.</p>';
      return;
    }
    host.innerHTML = rows.map(row => `<div class="comfy-row${row.used ? '' : ' unwired'}" title="${escapeHtml(row.used ? row.role : `${row.role} · loaded but not wired into the output`)}"><span class="comfy-role">${escapeHtml(row.role)}</span><span class="comfy-name">${escapeHtml(row.name)}</span><span class="comfy-strength off">${row.used ? '' : 'not wired'}</span></div>`).join('');
  }

  function renderLoraRows(rows) {
    const host = $('#meta-loras');
    const count = $('#meta-lora-count');
    if (!host) return;
    const all = rows || [];
    const active = all.filter(row => row.enabled);
    if (count) count.textContent = all.length ? `${active.length} active / ${all.length}` : '';
    if (!all.length) {
      host.innerHTML = '<p class="empty-note">No LoRAs in this graph.</p>';
      return;
    }
    const shown = comfyOnlyActive ? active : all;
    if (!shown.length) {
      host.innerHTML = '<p class="empty-note">Every LoRA slot is switched off.</p>';
      return;
    }
    host.innerHTML = shown.map(row => {
      const bits = [];
      if (row.strength) bits.push(`model ${row.strength}`);
      if (row.clip && row.clip !== row.strength) bits.push(`clip ${row.clip}`);
      return `<div class="comfy-row${row.enabled ? '' : ' off'}" title="${escapeHtml(row.enabled ? 'Active' : 'Switched off in the graph')}"><span class="comfy-role">LoRA</span><span class="comfy-name">${escapeHtml(row.name)}</span><span class="comfy-strength${row.enabled ? '' : ' off'}">${escapeHtml(bits.join(' · '))}</span></div>`;
    }).join('');
  }

  function renderNodeRows() {
    const host = $('#meta-nodes');
    if (!host) return;
    const input = $('#meta-node-filter');
    const needle = (input?.value || '').trim().toLowerCase();
    const rows = needle
      ? comfyNodes.filter(row => [row.id, row.class, row.title, row.group, row.values, row.state].join(' ').toLowerCase().includes(needle))
      : comfyNodes;
    const count = $('#meta-node-count');
    if (count) count.textContent = comfyNodes.length ? `${rows.length} / ${comfyNodes.length} nodes` : '';
    if (!rows.length) {
      host.innerHTML = `<p class="empty-note">${needle ? 'No node matches that filter.' : 'This image has no node list.'}</p>`;
      return;
    }
    host.innerHTML = rows.map(row => {
      const state = row.state ? `<span class="node-state">${escapeHtml(row.state)}</span>` : '';
      const title = row.title && row.title !== row.class ? `<span class="node-title">${escapeHtml(row.title)}</span>` : '';
      const body = row.values ? `<strong>${escapeHtml(row.values)}</strong>` : '<span>No widget values.</span>';
      const group = row.group ? `<span class="node-group">${escapeHtml(row.group)}</span>` : '';
      return `<details class="node-row" data-node="${escapeHtml(row.id)}"><summary><span class="node-id">#${escapeHtml(row.id)}</span><span class="node-class">${escapeHtml(row.class)}</span>${state}${title}</summary><div class="node-body">${body}${group}</div></details>`;
    }).join('');
  }

  function showMetaJson(id) {
    const box = $('#meta-json');
    const count = $('#meta-json-count');
    if (!box) return;
    if (!id) {
      box.value = '';
      if (count) count.textContent = '';
      return;
    }
    const brief = comfyBrief[id] || {};
    const missing = comfyJsonWhich === 'prompt'
      ? (brief.has_prompt === false ? 'This image has no API prompt. Only the canvas graph was saved.' : '')
      : (brief.has_workflow === false ? 'This image has no canvas graph. Only the API prompt was saved.' : '');
    if (missing) {
      box.value = missing;
      if (count) count.textContent = '';
      return;
    }
    box.value = 'Reading the graph…';
    jsonFor('comfy', id, comfyJsonWhich).then(text => {
      if (selected.comfy !== id || !box.isConnected) return;
      box.value = text;
      if (count) count.textContent = `${Math.max(1, Math.round(text.length / 1024))} KB`;
    }).catch(error => {
      if (selected.comfy !== id || !box.isConnected) return;
      box.value = error.message;
    });
  }

  function renderMetaDetail(detail) {
    renderKv($('#meta-glance'), detail.glance || []);
    renderKv($('#meta-sampling'), detail.sampling || []);
    const note = $('#meta-sampling-note');
    if (note) {
      const warnings = (detail.warnings || []).filter(text => /disagree|traced|A1111/i.test(text));
      note.textContent = warnings[0]
        || (detail.sampling?.length ? 'Values come from the saved parameters block when the image has one. Otherwise they were traced through the graph.' : '');
    }
    const positive = $('#meta-positive');
    const negative = $('#meta-negative');
    if (positive) { positive.value = detail.positive || ''; autoGrow(positive); }
    if (negative) { negative.value = detail.negative || ''; autoGrow(negative); }
    const source = $('#meta-prompt-source');
    if (source) {
      source.textContent = detail.prompt_source === 'saved parameters'
        ? 'from the saved block'
        : detail.prompt_source === 'graph'
          ? 'traced through the graph'
          : detail.prompt_source ? `from ${detail.prompt_source}` : '';
    }
    renderModelRows(detail.models || []);
    renderLoraRows(detail.loras || []);
    comfyNodes = detail.nodes || [];
    renderNodeRows();
    showMetaJson(selected.comfy);
  }

  function renderMetaGallery() {
    const host = $('#meta-gallery');
    if (!host) return;
    host.innerHTML = galleries.comfy.map(item => `<button type="button" class="thumb${selected.comfy === item.id ? ' selected' : ''}" data-id="${item.id}"><img src="${item.thumb}" alt="${escapeHtml(item.name)}"><span class="remove" data-remove="${item.id}" aria-label="Remove ${escapeHtml(item.name)}"><svg class="icon"><use href="#i-close"/></svg></span></button>`).join('');
    const count = $('#meta-count');
    if (count) count.textContent = `${galleries.comfy.length} image${galleries.comfy.length === 1 ? '' : 's'}`;
  }

  function selectImage(id) {
    selected.comfy = id;
    renderMetaGallery();
    renderMetaStage(id);
    renderMetaBadge(comfyBrief[id]);
    if (!id) {
      metaEmpty();
      return;
    }
    const cached = comfyDetail.get(id);
    if (cached) {
      renderMetaDetail(cached);
      return;
    }
    metaEmpty('Reading the graph…');
    renderMetaBadge(comfyBrief[id]);
    const token = ++comfyDetailToken;
    call('comfy_detail', 'comfy', id).then(payload => {
      if (token !== comfyDetailToken || selected.comfy !== id) return;
      if (!payload?.ok) {
        metaEmpty(payload?.error || 'Could not read that image.');
        toast(payload?.error || 'Could not read that image.', true);
        return;
      }
      comfyDetail.set(id, payload);
      renderMetaDetail(payload);
    }).catch(error => {
      if (token !== comfyDetailToken || selected.comfy !== id) return;
      metaEmpty(error.message);
      toast(error.message, true);
    });
  }

  async function saveMetaJson(which = comfyJsonWhich) {
    const id = selected.comfy;
    if (!id) { toast('Load an image first.', true); return; }
    if (webMode) {
      try {
        const url = `/api/comfy-file?page=comfy&id=${encodeURIComponent(id)}&which=${encodeURIComponent(which)}`;
        const response = await fetch(url);
        if (!response.ok) {
          let message = await response.text();
          try { message = JSON.parse(message).error || message; } catch { /* Plain text is fine. */ }
          toast(message, true);
          return;
        }
        const blob = await response.blob();
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = which === 'prompt' ? 'api-prompt.json' : 'workflow.json';
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 2000);
        toast('Saved the graph.');
      } catch (error) {
        toast(error.message, true);
      }
      return;
    }
    try {
      const response = await call('comfy_save', 'comfy', id, which);
      if (response?.ok) toast('Saved.');
      else if (response?.error) toast(response.error, true);
    } catch (error) {
      toast(error.message, true);
    }
  }

  // ---------------------------------------------------------------- history
  function historyItem(id) {
    return historyState.byId.get(id) || null;
  }

  function historyDate(seconds) {
    return seconds ? new Date(Number(seconds) * 1000).toLocaleString() : '—';
  }

  async function loadHistory(reset = false) {
    if (historyState.loading) {
      historyState.pending = true;
      if (reset) historyState.pendingReset = true;
      return;
    }
    if (reset) {
      historyState.offset = 0;
      historyState.items = [];
      historyState.byId.clear();
      historyState.selected = null;
      historyState.loaded = false;
    }
    historyState.loading = true;
    const galleryHost = $('#history-gallery');
    if (galleryHost && !historyState.items.length) galleryHost.innerHTML = '<p class="empty-note">Reading the history…</p>';
    try {
      const payload = await call('history_list', historyState.offset, 80, historyState.query, historyState.kind);
      if (!payload?.ok) throw new Error(payload?.error || 'Could not read the history.');
      const items = payload.items || [];
      items.forEach(item => {
        historyState.items.push(item);
        historyState.byId.set(item.id, item);
      });
      historyState.offset = historyState.items.length;
      historyState.total = Number(payload.total) || 0;
      historyState.hasMore = !!payload.has_more;
      historyState.runs = payload.runs || [];
      historyState.stats = payload.stats || null;
      historyState.loaded = true;
      if (historyState.selected && !historyState.byId.has(historyState.selected)) historyState.selected = null;
      if (!historyState.selected && historyState.items.length) historyState.selected = historyState.items[0].id;
      renderHistory();
    } catch (error) {
      toast(error.message, true);
      const host = $('#history-gallery');
      if (host && !historyState.items.length) host.innerHTML = '';
    } finally {
      historyState.loading = false;
      if (historyState.pending) {
        const again = historyState.pendingReset;
        historyState.pending = false;
        historyState.pendingReset = false;
        loadHistory(again);
      }
    }
  }

  function renderHistory() {
    renderHistoryGallery();
    renderHistoryDetail();
    renderHistoryStats();
    renderHistoryRuns();
  }

  function renderHistoryGallery() {
    const host = $('#history-gallery');
    if (!host) return;
    host.innerHTML = historyState.items.map(item => {
      const image = item.thumb
        ? `<img src="${item.thumb}" alt="${escapeHtml(item.name)}">`
        : `<span class="history-thumb-fallback">${escapeHtml(item.format || 'Image')}</span>`;
      return `<button type="button" class="thumb history-thumb${historyState.selected === item.id ? ' selected' : ''}" data-id="${item.id}" title="${escapeHtml(item.name)}">${image}<span class="history-badge">${escapeHtml(item.kind_label || 'Run')}</span></button>`;
    }).join('');
    const count = $('#history-count');
    if (count) {
      const shown = historyState.items.length;
      const total = historyState.total || 0;
      count.textContent = shown >= total ? `${total} image${total === 1 ? '' : 's'}` : `${shown} of ${total} images`;
    }
    const more = $('#history-more');
    if (more) more.hidden = !historyState.hasMore;
    const empty = $('#history-empty');
    if (empty) {
      if (!historyState.loaded) empty.textContent = 'Loading the history…';
      else if (!historyState.runs.length) empty.textContent = 'No runs yet. Tag an image on PixAI or WD, and it will appear here.';
      else empty.textContent = 'No images match that search.';
    }
  }

  function renderHistoryDetail() {
    const host = $('#history-detail');
    if (!host) return;
    const item = historyItem(historyState.selected);
    const buttons = ['#history-save-image', '#history-save-zip', '#history-folder', '#history-copy'].map(selector => $(selector));
    buttons.forEach(button => { if (button) button.disabled = !item; });
    if (!item) {
      host.innerHTML = '<p class="empty-note">Choose an image to see its result.</p>';
      return;
    }
    const rows = [
      ['Run', item.folder],
      ['Type', item.kind_label],
      ['Dimensions', item.width && item.height ? `${item.width} × ${item.height}` : 'Unknown'],
      ['File size', formatBytes(item.bytes)],
      ['Format', item.format || '—'],
      ['Modified', historyDate(item.mtime)],
    ];
    const preview = item.thumb ? `<img class="history-preview" src="${item.thumb}" alt="${escapeHtml(item.name)}">` : '';
    const rawSource = String(item.source || '').trim();
    const source = /^https?:\/\//i.test(rawSource) ? rawSource : '';
    const sourceHtml = source
      ? `<div class="history-source"><span>Source</span><div class="history-source-row"><a href="${escapeHtml(source)}" class="history-source-link" data-history-source="${escapeHtml(source)}" target="_blank" rel="noreferrer">${escapeHtml(source)}</a><button type="button" class="panel-copy" data-history-source-copy="${escapeHtml(source)}" title="Copy source link" aria-label="Copy source link"><svg class="icon"><use href="#i-copy"/></svg></button></div></div>`
      : '';
    const rating = Object.entries(item.rating || {})
      .map(([label, score]) => [label, Number(score)])
      .filter(([, score]) => Number.isFinite(score))
      .sort((a, b) => b[1] - a[1]);
    let ratingHtml = '';
    if (item.kind === 'pixai' || item.kind === 'wd') {
      if (rating.length) {
        const [label, score] = rating[0];
        const percent = Math.max(0, Math.min(100, score * 100));
        ratingHtml = `<div class="history-rating"><div class="history-rating-head"><span>Rating</span></div><div class="rating-row"><span>${escapeHtml(label)}</span><span class="rating-track"><i style="width:${percent}%"></i></span><span>${score.toFixed(2)}</span></div></div>`;
      } else {
        ratingHtml = `<div class="history-rating missing"><span>Rating scores were not saved for this older run.</span><button type="button" class="text-button" data-history-rate="${item.id}"${historyState.ratingBusy ? ' disabled' : ''}>${historyState.ratingBusy ? 'Rating…' : 'Rate image'}</button></div>`;
      }
    }
    const fields = (item.fields || []).map((field, index) => `
      <div class="history-field">
        <div class="history-field-head"><strong>${escapeHtml(field.label || 'Result')}</strong><button type="button" class="panel-copy" data-history-copy="${index}" title="Copy" aria-label="Copy"><svg class="icon"><use href="#i-copy"/></svg></button></div>
        <textarea rows="${Math.max(2, Number(field.rows) || 3)}" readonly>${escapeHtml(field.value || '')}</textarea>
      </div>`).join('');
    host.innerHTML = `${preview}<dl class="history-meta">${rows.map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`).join('')}</dl>${sourceHtml}${ratingHtml}${fields ? `<div class="history-fields">${fields}</div>` : '<p class="empty-note">No result files were found for this image.</p>'}`;
    requestAnimationFrame(() => growAll(host));
  }

  function renderHistoryStats() {
    const host = $('#history-stats');
    if (!host) return;
    const stats = historyState.stats;
    if (!stats) {
      host.innerHTML = '<p class="empty-note">The numbers appear after a run.</p>';
      return;
    }
    const cells = [
      ['All images', stats.total],
      ['PixAI', stats.pixai],
      ['WD', stats.wd],
      ['Captions', stats.caption],
      ['Grounding', stats.ground],
      ['Clothing', stats.clothes],
      ['Upscale', stats.upscale],
      ['Runs', stats.runs],
      ['On disk', formatBytes(stats.bytes)],
    ];
    host.innerHTML = cells.map(([label, value]) => `<div class="history-stat"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value ?? 0)}</strong></div>`).join('')
      + `<div class="history-stat"><span>Latest run</span><strong>${escapeHtml(historyDate(stats.last))}</strong></div>`;
  }

  function renderHistoryRuns() {
    const host = $('#history-runs');
    const count = $('#history-run-count');
    if (count) count.textContent = `${historyState.runs.length} run${historyState.runs.length === 1 ? '' : 's'}`;
    if (!host) return;
    if (!historyState.runs.length) {
      host.innerHTML = '<p class="empty-note">Each run is kept here, with its folder.</p>';
      return;
    }
    host.innerHTML = historyState.runs.map(run => `
      <div class="history-run">
        <button type="button" class="history-run-copy" data-history-run="${escapeHtml(run.id)}" title="Open this run's folder">
          <strong>${escapeHtml(run.kind_label)} · ${escapeHtml(run.name)}</strong>
          <small>${Number(run.count) || 0} image${Number(run.count) === 1 ? '' : 's'} · ${escapeHtml(historyDate(run.mtime))}${run.zip ? ' · zip ready' : ''}</small>
        </button>
        <button type="button" class="icon-button" data-history-run="${escapeHtml(run.id)}" aria-label="Open this run's folder"><svg class="icon"><use href="#i-folder"/></svg></button>
      </div>`).join('');
  }

  function selectHistory(id) {
    historyState.selected = id;
    renderHistoryGallery();
    renderHistoryDetail();
  }

  async function openHistoryFolder(key) {
    if (!key) return;
    if (webMode) {
      toast('That folder opened on the PC running MultiTagger.');
    }
    try { await call('history_open_folder', key); } catch (error) { toast(error.message, true); }
  }

  function openHistorySource(url) {
    if (!url || !/^https?:\/\//i.test(url)) return;
    if (webMode) {
      window.open(url, '_blank', 'noopener');
      return;
    }
    call('open_source', url).catch(error => toast(error.message, true));
  }

  async function saveHistory(what) {
    const id = historyState.selected;
    if (!id) return toast('Choose an image first.', true);
    if (webMode) {
      try {
        const response = await fetch(`/api/history-file?id=${encodeURIComponent(id)}&what=${encodeURIComponent(what)}`);
        if (!response.ok) {
          let message = await response.text();
          try { message = JSON.parse(message).error || message; } catch { /* Plain text is fine. */ }
          toast(message, true);
          return;
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const item = historyItem(id);
        const fallback = what === 'zip' ? 'MultiTagger.zip' : (item?.name || 'image');
        const link = document.createElement('a');
        link.href = url;
        link.download = fallback;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
        toast(what === 'zip' ? 'Saved the zip.' : 'Saved the image.');
      } catch (error) { toast(error.message, true); }
      return;
    }
    try {
      const response = await call('history_save', id, what);
      if (response?.ok) toast(what === 'zip' ? 'Saved the zip.' : 'Saved the image.');
      else if (response?.error) toast(response.error, true);
    } catch (error) { toast(error.message, true); }
  }

  function copyHistoryField(index) {
    const item = historyItem(historyState.selected);
    const field = item?.fields?.[Number(index)];
    if (!field) return;
    copyToClipboard(field.value || '').then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
  }

  function copyHistoryTags() {
    const item = historyItem(historyState.selected);
    if (!item) return;
    const text = item.tags || (item.fields || []).map(field => field.value).filter(Boolean).join('\n\n');
    copyToClipboard(text).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
  }

  async function rateHistory(id) {
    if (!id || historyState.ratingBusy) return;
    historyState.ratingBusy = true;
    renderHistoryDetail();
    try {
      const response = await call('history_rate', id);
      if (!response?.ok) {
        toast(response?.error || 'Could not rate that image.', true);
        return;
      }
      const item = historyItem(id);
      if (item) {
        item.rating = response.rating || {};
        historyState.byId.set(id, item);
      }
      toast('Rating updated.');
    } catch (error) {
      toast(error.message, true);
    } finally {
      historyState.ratingBusy = false;
      renderHistoryDetail();
    }
  }

  function previewItems(which) {
    if (which === 'history') return historyState.items;
    if (which === 'meta') return galleries.comfy;
    return galleries[which] || [];
  }

  function openPreview(which, id) {
    if (which === 'comfy') which = 'meta';
    const items = previewItems(which);
    const index = items.findIndex(item => item.id === id);
    if (index < 0) return;
    previewState = {which, index};
    if (which === 'history') selectHistory(id);
    else if (which === 'meta') selectImage(id);
    else if (which === 'caption') showCaption(id);
    else showResult(which, id);
    const dialog = $('#preview-dialog');
    if (!dialog.open) dialog.showModal();
    renderPreview();
  }

  function closePreview() {
    const dialog = $('#preview-dialog');
    if (dialog.open) dialog.close();
  }

  function stepPreview(delta) {
    if (!previewState) return;
    const items = previewItems(previewState.which);
    const next = previewState.index + delta;
    if (next < 0 || next >= items.length) return;
    previewState.index = next;
    const id = items[next].id;
    if (previewState.which === 'history') selectHistory(id);
    else if (previewState.which === 'meta') selectImage(id);
    else if (previewState.which === 'caption') showCaption(id);
    else showResult(previewState.which, id);
    renderPreview();
  }

  function renderPreview() {
    if (!previewState) return;
    const {which, index} = previewState;
    const items = previewItems(which);
    const item = items[index];
    if (!item) return;
    const total = items.length;
    $('#preview-name').textContent = item.name || 'Image';
    const counter = $('#preview-counter');
    counter.textContent = `${index + 1} / ${total}`;
    counter.hidden = total <= 1;
    const previous = $('#preview-prev');
    const following = $('#preview-next');
    previous.hidden = total <= 1;
    following.hidden = total <= 1;
    previous.disabled = index <= 0;
    following.disabled = index >= total - 1;

    const rows = [
      ['Dimensions', item.width && item.height ? `${item.width} × ${item.height}` : 'Unknown'],
      ['File size', formatBytes(item.bytes)],
      ['Type', item.format || '—'],
      ['Modified', item.mtime ? new Date(item.mtime * 1000).toLocaleString() : '—'],
    ];
    if (which === 'history') rows.unshift(['Run', item.folder || '—']);
    if (which === 'history' && item.source) rows.push(['Source', item.source]);

    const result = which === 'history' ? item : results[which]?.[item.id];
    let tags = '';
    if (which === 'meta') {
      const brief = comfyBrief[item.id];
      if (brief?.format_label) rows.push(['Format', brief.format_label]);
      if (brief?.nodes) rows.push(['Graph', `${brief.nodes} nodes · ${brief.links || 0} links`]);
      const detail = comfyDetail.get(item.id);
      if (detail) {
        const sampling = (detail.sampling || [])
          .filter(row => ['Steps', 'Sampler', 'CFG scale', 'Seed'].includes(row.label))
          .map(row => `${row.label} ${row.value}`);
        if (sampling.length) tags += `<h3>Sampling</h3><p>${escapeHtml(sampling.join(' · '))}</p>`;
        if (detail.positive) tags += `<h3>Positive</h3><p>${escapeHtml(detail.positive)}</p>`;
        if (detail.negative) tags += `<h3>Negative</h3><p>${escapeHtml(detail.negative)}</p>`;
      } else {
        call('comfy_detail', 'comfy', item.id).then(payload => {
          if (!payload?.ok) return;
          comfyDetail.set(item.id, payload);
          const stillShowing = $('#preview-dialog').open
            && previewState
            && previewItems(previewState.which)[previewState.index]?.id === item.id;
          if (stillShowing) renderPreview();
        }).catch(() => { /* The file facts are enough. */ });
      }
    }
    $('#preview-meta').innerHTML = rows.map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`).join('');

    if (result) {
      const rating = Object.entries(result.rating || {}).sort((a, b) => Number(b[1]) - Number(a[1]))[0];
      if (rating && Number(rating[1]) > 0) tags += `<div class="preview-tag-row"><span>Rating</span><strong>${escapeHtml(rating[0])} ${Number(rating[1]).toFixed(2)}</strong></div>`;
      const fields = result.fields || [];
      const combined = fields.find(field => field.id === 'combined') || fields.find(field => field.id === 'output') || fields.find(field => field.id === 'general') || fields[0];
      if (combined?.value) tags += `<h3>${escapeHtml(combined.label)}</h3><p>${escapeHtml(combined.value)}</p>`;
      if (result.prompt) tags += `<h3>Prompt</h3><p>${escapeHtml(result.prompt)}</p>`;
    }
    $('#preview-tags').innerHTML = tags;

    const token = ++previewToken;
    const image = $('#preview-image');
    const loading = $('#preview-loading');
    image.removeAttribute('src');
    image.alt = item.name || '';
    loading.hidden = false;
    call('preview', which === 'meta' ? 'comfy' : which, item.id).then(payload => {
      if (token !== previewToken) return;
      if (!payload?.ok) {
        loading.hidden = true;
        toast(payload?.error || 'Could not open that image.', true);
        return;
      }
      image.onload = () => { if (token === previewToken) loading.hidden = true; };
      image.onerror = () => {
        if (token !== previewToken) return;
        loading.hidden = true;
        toast('Could not show that image.', true);
      };
      image.src = payload.url;
      if (payload.width && !item.width) item.width = payload.width;
      if (payload.height && !item.height) item.height = payload.height;
      if (payload.bytes && !item.bytes) item.bytes = payload.bytes;
      if (payload.format && !item.format) item.format = payload.format;
    }).catch(error => {
      if (token !== previewToken) return;
      loading.hidden = true;
      toast(error.message, true);
    });
  }

  // -------------------------------------------------------------- upscale
  function setUpscaleView(view, save = true) {
    const next = view === 'workflow' ? 'workflow' : 'studio';
    upscaleState.view = next;
    const studio = $('#upscale-studio');
    const workflow = $('#upscale-workflow');
    if (studio) studio.hidden = next !== 'studio';
    if (workflow) workflow.hidden = next !== 'workflow';
    $$('#upscale-views [data-upscale-view]').forEach(button => {
      button.setAttribute('aria-selected', String(button.dataset.upscaleView === next));
    });
    if (next === 'workflow') {
      renderWorkflow();
      requestAnimationFrame(() => {
        const board = $('#wf-board');
        if (!upscaleWorkflow.fitInitialized && board && board.clientWidth > 0) {
          upscaleWorkflow.fit = board.clientWidth >= 700 && board.clientWidth < 1180;
          upscaleWorkflow.fitInitialized = true;
          const fitButton = $('#wf-fit');
          if (fitButton) fitButton.setAttribute('aria-pressed', String(upscaleWorkflow.fit));
          applyWorkflowFit();
          return;
        }
        drawWorkflowEdges();
      });
    } else {
      requestAnimationFrame(() => {
        layoutWorkGrid('upscale');
        updateUpscaleHints();
      });
    }
    if (save) savePref('upscale_view', next);
  }

  function setUpscaleStageMode(mode, save = true) {
    const next = ['compare', 'result', 'source'].includes(mode) ? mode : 'compare';
    upscaleState.stageMode = next;
    const viewer = $('#upscale-viewer');
    if (viewer) viewer.dataset.mode = next;
    $$('#upscale-stage-modes [data-stage-mode]').forEach(button => {
      button.setAttribute('aria-selected', String(button.dataset.stageMode === next));
    });
    const result = results.upscale[selected.upscale];
    const hasResult = !!result;
    $$('#upscale-stage-modes [data-stage-mode]').forEach(button => {
      const isSource = button.dataset.stageMode === 'source';
      button.disabled = !hasResult && !isSource;
    });
    const source = $('#upscale-source-img');
    const resultWrap = $('#upscale-result-wrap');
    const divider = $('#upscale-compare');
    const before = $('#upscale-badge-before');
    const after = $('#upscale-badge-after');
    if (source) source.hidden = !upscaleState.sourceUrl || next === 'result' && hasResult;
    if (resultWrap) {
      resultWrap.hidden = !hasResult || next === 'source';
      if (next !== 'compare') resultWrap.style.clipPath = '';
    }
    if (divider) divider.hidden = !hasResult || next !== 'compare';
    if (before) before.hidden = !hasResult || next !== 'compare';
    if (after) after.hidden = !hasResult || next !== 'compare';
    if (next === 'compare' && hasResult) {
      requestAnimationFrame(() => applyUpscaleCompare(upscaleState.compare));
    }
    if (save) savePref('upscale_compare', next !== 'source');
    updateUpscaleZoomNote();
  }

  function applyUpscaleCompare(value) {
    const clamped = Math.max(0, Math.min(1, Number(value) || 0.5));
    upscaleState.compare = clamped;
    const viewer = $('#upscale-viewer');
    const divider = $('#upscale-compare');
    const resultWrap = $('#upscale-result-wrap');
    if (!viewer) return;
    const box = upscaleImageBox();
    const x = box.left + box.width * clamped;
    viewer.style.setProperty('--upscale-compare', `${clamped * 100}%`);
    if (resultWrap && viewer.dataset.mode === 'compare') {
      resultWrap.style.clipPath = `inset(0 0 0 ${Math.round(x)}px)`;
    }
    if (divider) {
      const top = Math.max(0, Math.round(box.top));
      const bottom = Math.max(0, Math.round(box.viewerHeight - box.top - box.height));
      divider.style.left = `${Math.round(x)}px`;
      divider.style.top = `${top}px`;
      divider.style.bottom = `${bottom}px`;
    }
  }

  function upscaleImageBox() {
    const viewer = $('#upscale-viewer');
    if (!viewer) return {left: 0, top: 0, width: 0, height: 0, viewerWidth: 0, viewerHeight: 0};
    const rect = viewer.getBoundingClientRect();
    const image = $('#upscale-result-img')?.naturalWidth ? $('#upscale-result-img') : $('#upscale-source-img');
    const naturalWidth = image?.naturalWidth || 1;
    const naturalHeight = image?.naturalHeight || 1;
    const baseWidth = Math.min(rect.width, rect.height * naturalWidth / naturalHeight);
    const baseHeight = baseWidth * naturalHeight / naturalWidth;
    const scale = upscaleState.zoom > 0 ? upscaleState.zoom : 1;
    const centerX = rect.width / 2;
    const centerY = rect.height / 2;
    const baseLeft = (rect.width - baseWidth) / 2;
    const baseTop = (rect.height - baseHeight) / 2;
    return {
      left: centerX + (baseLeft - centerX) * scale + upscaleState.panX,
      top: centerY + (baseTop - centerY) * scale + upscaleState.panY,
      width: baseWidth * scale,
      height: baseHeight * scale,
      viewerWidth: rect.width,
      viewerHeight: rect.height,
    };
  }

  function upscaleFitScale() {
    const viewer = $('#upscale-viewer');
    const image = $('#upscale-result-img')?.naturalWidth ? $('#upscale-result-img') : $('#upscale-source-img');
    if (!viewer || !image?.naturalWidth || !image?.naturalHeight) return 1;
    const rect = viewer.getBoundingClientRect();
    return Math.min(rect.width / image.naturalWidth, rect.height / image.naturalHeight, 1);
  }

  function applyUpscaleTransform() {
    const scale = upscaleState.zoom > 0 ? upscaleState.zoom : 1;
    const transform = `translate(${upscaleState.panX}px, ${upscaleState.panY}px) scale(${scale})`;
    const source = $('#upscale-source-img');
    const result = $('#upscale-result-wrap');
    if (source) source.style.transform = transform;
    if (result) result.style.transform = transform;
    if (upscaleState.stageMode === 'compare' && !$('#upscale-result-wrap')?.hidden) {
      applyUpscaleCompare(upscaleState.compare);
    }
    updateUpscaleZoomNote();
  }

  function updateUpscaleZoomNote() {
    const note = $('#upscale-zoom-note');
    if (!note) return;
    const scale = (upscaleState.zoom > 0 ? upscaleState.zoom : 1) * upscaleFitScale();
    note.textContent = upscaleState.zoom > 0 ? `${Math.round(scale * 100)}%` : 'Fit';
  }

  function setUpscaleZoom(zoom) {
    upscaleState.zoom = Math.max(0, Math.min(8, Number(zoom) || 0));
    if (upscaleState.zoom === 0) {
      upscaleState.panX = 0;
      upscaleState.panY = 0;
    }
    applyUpscaleTransform();
  }

  function stepUpscaleZoom(direction) {
    const current = upscaleState.zoom > 0 ? upscaleState.zoom : upscaleFitScale();
    const factor = direction > 0 ? 1.35 : 1 / 1.35;
    setUpscaleZoom(current * factor);
  }

  function upscaleResultFor(id) {
    return results.upscale[id] || null;
  }

  async function showUpscale(id) {
    selected.upscale = id;
    renderGallery('upscale');
    updateUpscaleHints();
    renderUpscaleQueue();
    const token = ++upscaleState.token;
    const item = galleries.upscale.find(entry => entry.id === id);
    const result = upscaleResultFor(id);
    if (upscaleState.sourceId !== id) {
      upscaleState.zoom = 0;
      upscaleState.panX = 0;
      upscaleState.panY = 0;
      upscaleState.compare = 0.5;
    }
    const empty = $('#upscale-empty');
    const viewer = $('#upscale-viewer');
    if (!item) {
      upscaleState.sourceUrl = '';
      upscaleState.sourceId = '';
      if (empty) empty.hidden = false;
      if (viewer) viewer.dataset.mode = 'source';
      $$('#upscale-stage-modes [data-stage-mode]').forEach(button => button.setAttribute('aria-selected', String(button.dataset.stageMode === 'source')));
      const source = $('#upscale-source-img');
      if (source) {
        source.removeAttribute('src');
        source.hidden = true;
      }
      const resultWrap = $('#upscale-result-wrap');
      if (resultWrap) resultWrap.hidden = true;
      const divider = $('#upscale-compare');
      if (divider) divider.hidden = true;
      $('#upscale-badge-before') && ($('#upscale-badge-before').hidden = true);
      $('#upscale-badge-after') && ($('#upscale-badge-after').hidden = true);
      const note = $('#upscale-stage-note');
      if (note) note.textContent = 'Add an image, choose a recipe, then press Upscale all.';
      setUpscaleStageMode('source', false);
      return;
    }
    if (empty) empty.hidden = true;
    try {
      if (upscaleState.sourceId !== id || !upscaleState.sourceUrl) {
        const payload = await call('preview', 'upscale', id);
        if (token !== upscaleState.token) return;
        if (!payload?.ok) throw new Error(payload?.error || 'Could not open that image.');
        upscaleState.sourceUrl = payload.url;
        upscaleState.sourceId = id;
        if (item.width === undefined && payload.width) item.width = payload.width;
        if (item.height === undefined && payload.height) item.height = payload.height;
      }
      if (token !== upscaleState.token) return;
      const source = $('#upscale-source-img');
      if (source) {
        source.src = upscaleState.sourceUrl;
        source.hidden = false;
      }
      const note = $('#upscale-stage-note');
      if (result) {
        let resultUrl = upscalePreviewCache.get(id) || result.url || '';
        if (!resultUrl) {
          try {
            const preview = await call('upscale_preview', id);
            if (token !== upscaleState.token) return;
            if (!preview?.ok) throw new Error(preview?.error || 'Could not open that result.');
            resultUrl = preview.url;
            upscalePreviewCache.set(id, resultUrl);
            while (upscalePreviewCache.size > 6) {
              upscalePreviewCache.delete(upscalePreviewCache.keys().next().value);
            }
          } catch (error) {
            if (token !== upscaleState.token) return;
            toast(error.message, true);
          }
        }
        if (resultUrl) {
          result.url = resultUrl;
          const resultImage = $('#upscale-result-img');
          if (resultImage) resultImage.src = resultUrl;
        }
        const resultWrap = $('#upscale-result-wrap');
        if (resultWrap) resultWrap.hidden = false;
        if (note) {
          note.textContent = `${result.source_width} × ${result.source_height} → ${result.output_width} × ${result.output_height} px · ×${result.scale} · Creativity ${result.creativity} · ${result.seconds_text} · ${result.device}`;
        }
        setUpscaleStageMode(upscaleState.stageMode === 'source' ? 'compare' : upscaleState.stageMode, false);
      } else {
        const resultWrap = $('#upscale-result-wrap');
        if (resultWrap) resultWrap.hidden = true;
        const resultImage = $('#upscale-result-img');
        if (resultImage) resultImage.removeAttribute('src');
        const divider = $('#upscale-compare');
        if (divider) divider.hidden = true;
        $('#upscale-badge-before') && ($('#upscale-badge-before').hidden = true);
        $('#upscale-badge-after') && ($('#upscale-badge-after').hidden = true);
        if (note) {
          note.textContent = `${item.name || 'Image'} · ${item.width || '?'} × ${item.height || '?'} px · choose a recipe and press Upscale all.`;
        }
        if (viewer) viewer.dataset.mode = 'source';
        setUpscaleStageMode('source', false);
      }
      applyUpscaleTransform();
    } catch (error) {
      if (token !== upscaleState.token) return;
      toast(error.message, true);
    }
  }

  function renderUpscaleQueue() {
    const host = $('#upscale-queue');
    if (!host) return;
    const entries = Object.values(results.upscale);
    const count = $('#upscale-queue-count');
    if (count) count.textContent = entries.length ? `${entries.length} result${entries.length === 1 ? '' : 's'}` : 'Nothing yet';
    if (!entries.length) {
      host.innerHTML = '<p class="empty-note">Upscaled images appear here with their size and time. Keep the result, or send it back as a new source.</p>';
      return;
    }
    host.innerHTML = entries.map(result => `
      <article class="upscale-card${selected.upscale === result.id ? ' selected' : ''}" data-upscale-id="${escapeHtml(result.id)}">
        <button type="button" class="upscale-card-thumb" data-upscale-open="${escapeHtml(result.id)}" title="Show this result">
          <img src="${result.thumb || result.url || ''}" alt="${escapeHtml(result.output_name || result.name)}" loading="lazy">
        </button>
        <div class="upscale-card-copy">
          <strong>${escapeHtml(result.output_name || result.name)}</strong>
          <small>${result.source_width} × ${result.source_height} → ${result.output_width} × ${result.output_height} px · ×${result.scale} · C${result.creativity}</small>
          <small>${escapeHtml(result.seconds_text || '')} · ${escapeHtml(result.device || 'GPU')} · ${formatBytes(result.bytes)}</small>
        </div>
        <div class="upscale-card-actions">
          <button type="button" class="button secondary compact" data-upscale-open="${escapeHtml(result.id)}">View</button>
          <button type="button" class="button secondary compact" data-upscale-again="${escapeHtml(result.id)}" title="Add the result back to the gallery">Again</button>
        </div>
      </article>`).join('');
  }

  async function upscaleAgain(id) {
    const result = upscaleResultFor(id);
    if (!result) return toast('That result is gone.', true);
    try {
      const payload = await call('resend_upscale', id);
      absorb('upscale', payload);
      if (payload.items?.length) {
        toast('Result added to the gallery. Press Upscale all to go again.');
        showUpscale(payload.items[0].id);
      } else {
        toast(payload.warnings?.[0] || 'Could not add that result.', true);
      }
    } catch (error) {
      toast(error.message, true);
    }
  }

  const WORKFLOW_DEFAULTS = {
    source: {x: 32, y: 66},
    recipe: {x: 32, y: 296},
    imagesr: {x: 360, y: 156},
    polish: {x: 666, y: 58},
    result: {x: 936, y: 198},
  };

  function workflowPositions() {
    if (!upscaleWorkflow.loaded) {
      upscaleWorkflow.loaded = true;
      try {
        const saved = JSON.parse(localStorage.getItem('multiTagger.upscaleWorkflow') || '{}');
        if (saved && typeof saved === 'object') upscaleWorkflow.positions = saved;
      } catch { /* Defaults are fine. */ }
    }
    const positions = {};
    Object.entries(WORKFLOW_DEFAULTS).forEach(([id, point]) => {
      const saved = upscaleWorkflow.positions[id];
      positions[id] = saved && Number.isFinite(saved.x) && Number.isFinite(saved.y) ? saved : {...point};
    });
    return positions;
  }

  function saveWorkflowPositions() {
    try { localStorage.setItem('multiTagger.upscaleWorkflow', JSON.stringify(upscaleWorkflow.positions)); } catch { /* Not fatal. */ }
  }

  function workflowNodeSummary(id) {
    const scale = upscaleScale();
    const creativity = Number($('#upscale-creativity')?.value || 4);
    const polish = Number($('#upscale-polish')?.value || 0);
    const item = galleries.upscale.find(entry => entry.id === selected.upscale);
    const result = upscaleResultFor(selected.upscale);
    if (id === 'source') return item ? `<div class="wf-thumb">${item.thumb ? `<img src="${item.thumb}" alt="">` : ''}<div><b>${escapeHtml(item.name || 'Image')}</b><small>${item.width || '?'} × ${item.height || '?'} · ${galleries.upscale.length} queued</small></div></div>` : '<div class="wf-muted">No image selected. Add one in Studio.</div>';
    if (id === 'recipe') return `<div class="wf-kv"><span>Scale</span><b>×${scale}</b></div><div class="wf-kv"><span>Creativity</span><b>${creativity}</b></div><div class="wf-kv"><span>Polish</span><b>${polish}</b></div>`;
    if (id === 'imagesr') return `<div class="wf-kv"><span>Model</span><b>Q8_0 GGUF</b></div><div class="wf-kv"><span>Tile</span><b>1024 px</b></div><div class="wf-kv"><span>Overlap</span><b>${Math.round(Number($('#upscale-overlap')?.value || 0.25) * 100)}%</b></div>`;
    if (id === 'polish') return polish > 0 ? `<div class="wf-kv"><span>Unsharp mask</span><b>${polish}</b></div><div class="wf-kv"><span>State</span><b>On</b></div>` : '<div class="wf-muted">Bypassed. The wire skips this node.</div>';
    if (id === 'result') return result ? `<div class="wf-result"><img src="${result.thumb || result.url || ''}" alt=""><small>${result.output_width} × ${result.output_height} · ${result.seconds_text || ''}</small></div>` : '<div class="wf-muted">Run the graph to fill this node.</div>';
    return '';
  }

  function renderWorkflow() {
    const host = $('#wf-nodes');
    if (!host) return;
    const positions = workflowPositions();
    const polish = Number($('#upscale-polish')?.value || 0);
    const nodes = [
      {id: 'source', title: 'Source', kind: 'reference', icon: 'i-image'},
      {id: 'recipe', title: 'Recipe', kind: 'reference', icon: 'i-sliders'},
      {id: 'imagesr', title: 'Kandinsky ImageSR', kind: 'operator', icon: 'i-upscale'},
      {id: 'polish', title: 'Polish', kind: 'effect', icon: 'i-spark', bypass: polish <= 0},
      {id: 'result', title: 'Result', kind: 'subject', icon: 'i-download'},
    ];
    const ports = {
      source: '<span class="wf-port wf-port-out" data-wf-port="out"></span>',
      recipe: '<span class="wf-port wf-port-out" data-wf-port="out"></span>',
      imagesr: '<span class="wf-port wf-port-in" data-wf-port="image"></span><span class="wf-port wf-port-in wf-port-in-recipe" data-wf-port="recipe"></span><span class="wf-port wf-port-out" data-wf-port="out"></span>',
      polish: '<span class="wf-port wf-port-in" data-wf-port="in"></span><span class="wf-port wf-port-out" data-wf-port="out"></span>',
      result: '<span class="wf-port wf-port-in" data-wf-port="in"></span>',
    };
    host.innerHTML = nodes.map(node => {
      const point = positions[node.id];
      return `<article class="wf-node wf-node-${node.kind}${node.bypass ? ' is-bypassed' : ''}${upscaleWorkflow.selected === node.id ? ' selected' : ''}" data-wf-node="${node.id}" style="left:${point.x}px;top:${point.y}px">
        <header><svg class="icon"><use href="#${node.icon}"/></svg><span>${escapeHtml(node.title)}</span>${node.id === 'imagesr' ? '<em>1 step</em>' : ''}</header>
        <div class="wf-node-body">${workflowNodeSummary(node.id)}</div>
        ${ports[node.id] || ''}
      </article>`;
    }).join('');
    host.querySelectorAll('[data-wf-node]').forEach(node => {
      node.addEventListener('pointerdown', startWorkflowDrag);
      node.addEventListener('click', event => {
        if (event.target.closest('[data-wf-node]') !== node) return;
        upscaleWorkflow.selected = node.dataset.wfNode;
        renderWorkflowInspector();
        renderWorkflow();
        requestAnimationFrame(drawWorkflowEdges);
      });
    });
    const fitButton = $('#wf-fit');
    if (fitButton) fitButton.setAttribute('aria-pressed', String(upscaleWorkflow.fit));
    applyWorkflowFit();
    renderWorkflowInspector();
  }

  function applyWorkflowFit() {
    const canvas = $('#wf-canvas');
    const board = $('#wf-board');
    if (!canvas || !board) return;
    const scale = upscaleWorkflow.fit ? Math.max(0.2, Math.min(1, (board.clientWidth - 10) / 1180)) : 1;
    canvas.style.width = '1180px';
    canvas.style.height = '560px';
    canvas.style.transform = scale === 1 ? '' : `scale(${scale})`;
    board.classList.toggle('is-fit', scale < 1);
    drawWorkflowEdges();
  }

  function drawWorkflowEdges() {
    const board = $('#wf-board');
    const canvas = $('#wf-canvas');
    const svg = $('#wf-edges');
    if (!board || !canvas || !svg) return;
    const rect = canvas.getBoundingClientRect();
    const scale = rect.width > 0 ? rect.width / 1180 : 1;
    svg.setAttribute('viewBox', '0 0 1180 560');
    svg.setAttribute('width', '1180');
    svg.setAttribute('height', '560');
    const port = (node, name) => {
      const element = canvas.querySelector(`[data-wf-node="${node}"] [data-wf-port="${name}"]`);
      if (!element) return null;
      const box = element.getBoundingClientRect();
      return {
        x: (box.left - rect.left) / scale + box.width / (2 * scale),
        y: (box.top - rect.top) / scale + box.height / (2 * scale),
      };
    };
    const path = (from, to) => {
      if (!from || !to) return '';
      const bend = Math.max(36, Math.abs(to.x - from.x) * 0.45);
      return `M ${from.x} ${from.y} C ${from.x + bend} ${from.y}, ${to.x - bend} ${to.y}, ${to.x} ${to.y}`;
    };
    const polish = Number($('#upscale-polish')?.value || 0);
    const edges = [
      ['source', 'out', 'imagesr', 'image', 'image'],
      ['recipe', 'out', 'imagesr', 'recipe', 'text'],
      ['imagesr', 'out', polish > 0 ? 'polish' : 'result', polish > 0 ? 'in' : 'in', 'image'],
    ];
    if (polish > 0) edges.push(['polish', 'out', 'result', 'in', 'image']);
    svg.innerHTML = edges.map(([fromNode, fromPort, toNode, toPort, kind]) => {
      const d = path(port(fromNode, fromPort), port(toNode, toPort));
      return d ? `<path class="wf-edge wf-edge-${kind}" d="${d}"/>` : '';
    }).join('');
  }

  function startWorkflowDrag(event) {
    if (event.button !== 0) return;
    const node = event.currentTarget;
    if (event.target.closest('.wf-port')) return;
    const board = $('#wf-board');
    if (!board) return;
    const id = node.dataset.wfNode;
    const startX = event.clientX;
    const startY = event.clientY;
    const start = {x: node.offsetLeft, y: node.offsetTop};
    upscaleWorkflow.selected = id;
    upscaleWorkflow.dragging = {id, node, startX, startY, start};
    node.setPointerCapture?.(event.pointerId);
    node.addEventListener('pointermove', moveWorkflowDrag);
    node.addEventListener('pointerup', endWorkflowDrag, {once: true});
    node.addEventListener('pointercancel', endWorkflowDrag, {once: true});
  }

  function moveWorkflowDrag(event) {
    const drag = upscaleWorkflow.dragging;
    if (!drag) return;
    const canvas = $('#wf-canvas');
    const scale = canvas && canvas.getBoundingClientRect().width > 0
      ? canvas.getBoundingClientRect().width / 1180
      : 1;
    const x = Math.max(0, drag.start.x + (event.clientX - drag.startX) / scale);
    const y = Math.max(0, drag.start.y + (event.clientY - drag.startY) / scale);
    drag.node.style.left = `${x}px`;
    drag.node.style.top = `${y}px`;
    upscaleWorkflow.positions[drag.id] = {x, y};
    drawWorkflowEdges();
  }

  function endWorkflowDrag(event) {
    const drag = upscaleWorkflow.dragging;
    if (!drag) return;
    drag.node.removeEventListener('pointermove', moveWorkflowDrag);
    if (drag.node.hasPointerCapture?.(event.pointerId)) drag.node.releasePointerCapture(event.pointerId);
    upscaleWorkflow.dragging = null;
    saveWorkflowPositions();
    renderWorkflow();
  }

  function workflowInspectorField(label, control, hint = '') {
    return `<label class="wf-field"><span>${escapeHtml(label)}</span>${control}${hint ? `<small>${hint}</small>` : ''}</label>`;
  }

  function renderWorkflowInspector() {
    const host = $('#wf-inspector');
    if (!host) return;
    const id = upscaleWorkflow.selected || 'source';
    const item = galleries.upscale.find(entry => entry.id === selected.upscale);
    const result = upscaleResultFor(selected.upscale);
    const scale = upscaleScale();
    const creativity = Number($('#upscale-creativity')?.value || 4);
    const polish = Number($('#upscale-polish')?.value || 0);
    let body = '';
    if (id === 'source') {
      body = `<div class="wf-inspector-title"><svg class="icon"><use href="#i-image"/></svg><div><h3>Source</h3><small>${galleries.upscale.length} image${galleries.upscale.length === 1 ? '' : 's'} in the queue</small></div></div>
        ${item ? `<div class="wf-source-card">${item.thumb ? `<img src="${item.thumb}" alt="">` : ''}<div><b>${escapeHtml(item.name || 'Image')}</b><small>${item.width || '?'} × ${item.height || '?'} px</small></div></div>` : '<p class="microcopy">No image selected. Add one from the Studio gallery.</p>'}
        <div class="button-row"><button type="button" class="button secondary compact" data-wf-action="add">Add images</button><button type="button" class="button secondary compact" data-wf-action="studio">Open Studio</button></div>
        <p class="microcopy">Every image in the Studio gallery runs through this graph. ${item ? 'The selected one is previewed.' : ''}</p>`;
    } else if (id === 'recipe') {
      body = `<div class="wf-inspector-title"><svg class="icon"><use href="#i-sliders"/></svg><div><h3>Recipe</h3><small>Scale and creativity</small></div></div>
        ${workflowInspectorField('Scale', `<div class="wf-scale-row">${[1, 2, 4].map(value => `<button type="button" data-wf-scale="${value}" class="${scale === value ? 'active' : ''}">×${value}</button>`).join('')}</div>`)}
        ${workflowInspectorField('Creativity', `<input id="wf-creativity" type="range" min="0" max="8" step="1" value="${creativity}">`, `<span id="wf-creativity-read">${creativity} · ${CREATIVITY_NAMES[creativity] || 'Balanced'} · t ${CREATIVITY_TIMESTEPS[scale]?.[creativity] ?? ''}</span>`)}
        ${workflowInspectorField('Polish', `<input id="wf-polish" type="range" min="0" max="100" step="5" value="${polish}">`, polish > 0 ? `${polish} · unsharp mask after the model` : '0 · polish node bypassed')}
        <div class="button-row"><button type="button" class="button primary compact" data-wf-action="run">Run workflow</button></div>`;
    } else if (id === 'imagesr') {
      const model = (state?.upscale_models || [])[0];
      body = `<div class="wf-inspector-title"><svg class="icon"><use href="#i-upscale"/></svg><div><h3>Kandinsky ImageSR</h3><small>1-step operator</small></div></div>
        <div class="wf-facts"><div><span>Model</span><b>Q8_0 GGUF</b></div><div><span>Transformer</span><b>4.4 GB</b></div><div><span>Tile</span><b>1024 px</b></div><div><span>Overlap</span><b>${Math.round(Number($('#upscale-overlap')?.value || 0.25) * 100)}%</b></div><div><span>Queue</span><b>${galleries.upscale.length} images</b></div></div>
        <p class="microcopy">${model?.ready ? 'The weights are on disk.' : 'The first run downloads 4.2 GB.'} One step per tile; the VAE is tiled on the GPU.</p>
        <div class="button-row"><button type="button" class="button primary compact" data-wf-action="run">Run workflow</button></div>`;
    } else if (id === 'polish') {
      body = `<div class="wf-inspector-title"><svg class="icon"><use href="#i-spark"/></svg><div><h3>Polish</h3><small>Optional unsharp mask</small></div></div>
        ${workflowInspectorField('Amount', `<input id="wf-polish" type="range" min="0" max="100" step="5" value="${polish}">`, polish > 0 ? `${polish} · radius 1.15 px` : '0 · bypassed')}
        <p class="microcopy">Polish runs after the VAE decode. It sharpens edges but cannot add detail. 10–20 is a light touch; above 40 starts to look crunchy.</p>
        <div class="button-row"><button type="button" class="button secondary compact" data-wf-action="bypass">${polish > 0 ? 'Bypass node' : 'Enable polish'}</button></div>`;
    } else {
      body = `<div class="wf-inspector-title"><svg class="icon"><use href="#i-download"/></svg><div><h3>Result</h3><small>The exported image</small></div></div>
        ${result ? `<div class="wf-result-card"><img src="${result.thumb || result.url || ''}" alt=""><b>${escapeHtml(result.output_name)}</b><small>${result.output_width} × ${result.output_height} px · ${formatBytes(result.bytes)}</small></div>` : '<p class="microcopy">Nothing yet. Run the graph and the result lands here.</p>'}
        ${workflowInspectorField('Format', `<select id="wf-result-format"><option value="png"${($('#upscale-format')?.value || 'png') === 'png' ? ' selected' : ''}>PNG · lossless</option><option value="webp"${$('#upscale-format')?.value === 'webp' ? ' selected' : ''}>WebP</option><option value="jpeg"${$('#upscale-format')?.value === 'jpeg' ? ' selected' : ''}>JPEG</option></select>`)}
        <div class="button-row"><button type="button" class="button secondary compact" data-wf-action="zip" ${result ? '' : 'disabled'}>Save zip</button><button type="button" class="button secondary compact" data-wf-action="folder">Folder</button></div>`;
    }
    host.innerHTML = body;
  }

  const CREATIVITY_NAMES = ['Faithful', 'Faithful', 'Gentle', 'Gentle', 'Balanced', 'Detail', 'Detail', 'Inventive', 'Inventive'];
  const CREATIVITY_TIMESTEPS = {
    1: [0.005, 0.01, 0.015, 0.02, 0.025, 0.035, 0.05, 0.07, 0.10],
    2: [0.07, 0.086, 0.118, 0.134, 0.15, 0.18, 0.21, 0.27, 0.30],
    4: [0.17, 0.1885, 0.207, 0.2255, 0.244, 0.278, 0.312, 0.346, 0.38],
  };

  function workflowAction(action) {
    if (action === 'run') {
      start('upscale');
      return;
    }
    if (action === 'add' || action === 'studio') {
      if (action === 'studio') setUpscaleView('studio');
      else addFiles('upscale').catch(error => toast(error.message, true));
      return;
    }
    if (action === 'bypass') {
      const polish = $('#upscale-polish');
      const next = Number(polish?.value || 0) > 0 ? 0 : (upscaleState.lastPolish || 15);
      if (polish) polish.value = next;
      if (next > 0) upscaleState.lastPolish = next;
      updateUpscaleHints();
      savePref('upscale_polish', next);
      renderWorkflow();
      return;
    }
    if (action === 'zip') saveZip('upscale');
    if (action === 'folder') openFolder('upscale');
  }

  function settingsFor(which) {
    if (which === 'upscale') {
      return {
        model: $('#upscale-model').value,
        scale: upscaleScale(),
        creativity: Number($('#upscale-creativity').value),
        overlap: Number($('#upscale-overlap').value),
        tile_batch: Number($('#upscale-tile-batch').value),
        polish: Number($('#upscale-polish').value),
        quality: Number($('#upscale-quality').value),
        max_side: Number($('#upscale-max-side').value),
        format: $('#upscale-format').value,
        selected: selected.upscale,
        items: galleries.upscale.map(item => item.id),
      };
    }
    if (which === 'tag') {
      return {
        model: $('#tag-model').value,
        model2: $('#tag-model-2').value,
        general: Number($('#tag-general').value),
        character: Number($('#tag-character').value),
        general_mcut: $('#tag-general-mcut').checked,
        character_mcut: $('#tag-character-mcut').checked,
        merge: $('#tag-merge').checked,
        prepend: $('#tag-prepend').value,
        append: $('#tag-append').value,
        style: $('#tag-style').value,
        auto: $('#tag-auto').checked,
        selected: selected.tag,
        items: galleries.tag.map(item => item.id),
      };
    }
    if (which === 'caption') {
      return {
        model: $('#caption-model').value,
        prompt: $('#caption-prompt').value,
        request: $('#caption-request').value,
        temperature: Number($('#caption-temperature').value),
        max_tokens: Number($('#caption-tokens').value),
        items: galleries.caption.map(item => item.id),
      };
    }
    if (which === 'ground') {
      const everything = galleries.ground.map(item => item.id);
      const again = !!$('#ground-refresh')?.checked;
      return {
        quantize: $('#ground-quantize').value,
        edge: Number($('#ground-edge').value),
        max_tokens: Number($('#ground-tokens').value),
        recaption: $('#ground-recaption').checked,
        captions: {...groundCaptions},
        items: again ? everything : everything.filter(id => !results.ground[id]),
        selected: selected.ground,
      };
    }
    if (which === 'clothes') {
      const model = $('#clothes-model').value;
      return {
        model,
        categories: clothesSelectionFor(model),
        selection: {...clothesSelection},
        background: $('#clothes-background').value,
        edge: Number($('#clothes-edge').value),
        items: galleries.clothes.map(item => item.id),
        selected: selected.clothes,
      };
    }
    return {
      model: $('#pixai-model').value,
      general: Number($('#pixai-general').value),
      character: Number($('#pixai-character').value),
      style: $('#pixai-style').value,
      auto: $('#pixai-auto').checked,
      selected: selected.pixai,
      items: galleries.pixai.map(item => item.id),
    };
  }

  function setRunning(which, value, message) {
    runningPage = value ? which : '';
    document.body.classList.toggle('is-running', value);
    const start = $('#' + which + '-start');
    const stop = $('#' + which + '-stop');
    if (start) start.disabled = value;
    if (stop) stop.hidden = !value;
    if (message) $('#' + which + '-status').textContent = message;
    const progress = $('#' + which + '-progress');
    if (progress) progress.hidden = !value;
    if (value) {
      const bar = $('#' + which + '-progress i');
      if (bar) bar.style.width = '0%';
    }
  }

  function pickWebFile(accept, handler, multiple = false) {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = accept;
    input.multiple = multiple;
    input.style.display = 'none';
    document.body.append(input);
    input.addEventListener('change', async () => {
      try {
        await handler(multiple ? [...input.files] : input.files[0]);
      } catch (error) {
        toast(error.message, true);
      } finally {
        input.remove();
      }
    }, {once: true});
    input.click();
  }

  async function uploadFiles(which, files) {
    const list = [...(files || [])];
    if (!list.length) return;
    for (const file of list) {
      try {
        const response = await fetch(`/api/upload?page=${encodeURIComponent(which)}`, {
          method: 'POST',
          headers: {'Content-Type': file.type || 'application/octet-stream', 'X-Filename': encodeURIComponent(file.name || 'image')},
          body: file,
        });
        if (!response.ok) {
          let message = await response.text();
          try { message = JSON.parse(message).error || message; } catch { /* Plain text is fine. */ }
          toast(message, true);
          continue;
        }
        absorb(which, await response.json());
      } catch (error) {
        toast(error.message, true);
      }
    }
  }

  async function addFiles(which) {
    if (webMode) {
      pickWebFile('image/*,video/*', files => uploadFiles(which, files), true);
      return;
    }
    const payload = await call('pick_media', which);
    absorb(which, payload);
  }

  function absorb(which, payload) {
    (payload.warnings || []).forEach(warning => toast(warning, true));
    if (!payload.items?.length) return;
    const key = galleryKey(which);
    galleries[key].push(...payload.items);
    if (key === 'ground') {
      payload.items.forEach(item => {
        if (item.caption && !Object.prototype.hasOwnProperty.call(groundCaptions, item.id)) groundCaptions[item.id] = item.caption;
      });
    }
    lastClicked[key] = null;
    Object.assign(comfyBrief, payload.meta || {});
    if (!selected[key]) selected[key] = payload.items[0].id;
    renderGallery(key);
    renderMetaGallery();
    if (key === 'comfy') selectImage(selected.comfy);
    else if (key === 'caption' && selected.caption) showCaption(selected.caption);
    else if (key === 'ground' && selected.ground) showGround(selected.ground);
    else if (key === 'clothes' && selected.clothes) showClothes(selected.clothes);
    else if (key === 'upscale' && selected.upscale) showUpscale(selected.upscale);
  }

  async function start(which, only = null) {
    if (runningPage) return toast('A run is already going.', true);
    if (!galleries[which]?.length) return toast(`Add at least one image, then press ${which === 'upscale' ? 'Upscale all' : 'Start'}.`, true);
    const settings = settingsFor(which);
    if (Array.isArray(only) && only.length) settings.items = only;
    if (!settings.items.length) {
      if (which === 'ground') return toast('Everything here is already grounded. Tick Ground again to redo it.', true);
      return toast(`Add at least one image, then press ${which === 'upscale' ? 'Upscale all' : 'Start'}.`, true);
    }
    if (which !== 'caption' && which !== 'ground' && which !== 'clothes') promptTarget = which;
    setRunning(which, true, 'Starting…');
    if (which === 'upscale') {
      const readyModel = (state?.upscale_models || [])[0]?.ready;
      $('#' + which + '-status-detail').textContent = readyModel
        ? 'The Q8_0 model is local. Loading it onto the GPU…'
        : 'The first run downloads 4.2 GB; after that the model is local.';
    } else {
      $('#' + which + '-status-detail').textContent = 'The model downloads only if it is not already in models.';
    }
    try {
      const method = which === 'tag' ? 'start_tag' : which === 'pixai' ? 'start_pixai' : which === 'ground' ? 'start_ground' : which === 'clothes' ? 'start_clothes' : which === 'upscale' ? 'start_upscale' : 'start_caption';
      const response = await call(method, settings);
      if (!response?.ok) {
        setRunning(which, false, 'Ready when you are.');
        if (response?.error) toast(response.error, true);
      }
    } catch (error) {
      setRunning(which, false, 'Ready when you are.');
      toast(error.message, true);
    }
  }

  function onProgress(event) {
    if (!event) return;
    if (event.phase === 'gpu') {
      updatePcInfo(event);
      return;
    }
    if (event.page === 'prompt' || event.phase === 'token' || event.phase === 'prompt-done') {
      const box = $('#' + promptTarget + '-prompt');
      if (event.text != null && box) {
        box.value = event.text;
        autoGrow(box);
      }
      if (event.phase === 'prompt-done') {
        if (results[promptTarget][selected[promptTarget]]) results[promptTarget][selected[promptTarget]].prompt = event.text || '';
        toast('Prompt ready.');
        if (!runningPage) return;
      }
      if (event.phase === 'error' && event.page === 'prompt') {
        toast(event.message, true);
        return;
      }
      if (event.message && runningPage) $('#' + runningPage + '-status-detail').textContent = event.message;
      return;
    }
    const which = event.page;
    if (!which || !$('#' + which + '-status')) return;
    if (which === 'ground') {
      if (event.phase === 'item' && event.id && event.result) {
        results.ground[event.id] = event.result;
        groundCaptions[event.id] = event.result.caption || '';
        if (selected.ground === event.id) {
          const box = $('#ground-caption-text');
          if (box && document.activeElement !== box) {
            box.value = event.result.caption || '';
            autoGrow(box);
          }
          renderGroundStage(event.id);
          renderGroundWords(event.id);
        }
      }
      if (event.phase === 'caption-done' && event.item) {
        groundCaptions[event.item] = event.text || '';
        if (selected.ground === event.item) {
          const box = $('#ground-caption-text');
          if (box && document.activeElement !== box) {
            box.value = event.text || '';
            autoGrow(box);
          }
          showGround(event.item);
        }
        toast('Caption ready.');
      }
    }
    if (which === 'clothes' && event.phase === 'item' && event.id && event.result) {
      results.clothes[event.id] = event.result;
      if (selected.clothes === event.id) {
        renderClothesCategories(event.id);
        renderClothesStage(event.id);
      }
    }
    if (which === 'upscale' && event.phase === 'item' && event.id && event.result) {
      results.upscale[event.id] = event.result;
      renderUpscaleQueue();
      if (upscaleState.view === 'workflow') renderWorkflow();
      if (selected.upscale === event.id) showUpscale(event.id);
    }
    if (event.message) $('#' + which + '-status').textContent = event.message;
    if (event.message) $('#' + which + '-status-detail').textContent = event.message;
    const bar = $('#' + which + '-progress i');
    if (bar && typeof event.fraction === 'number') bar.style.width = `${Math.round(event.fraction * 100)}%`;
    if (event.phase === 'done') {
      if (which === 'ground' || which === 'clothes') Object.assign(results[which], event.results || {});
      else results[which] = event.results || {};
      const pool = results[which];
      const first = selected[which] && pool[selected[which]] ? selected[which] : Object.keys(pool)[0];
      if (which === 'caption') {
        if (first) showCaption(first);
      } else if (which === 'ground') {
        showGround(selected.ground || first || null);
      } else if (which === 'clothes') {
        showClothes(selected.clothes || first || null);
      } else {
        if (first) showResult(which, first);
        if (event.prompt && $('#' + which + '-prompt')) {
          $('#' + which + '-prompt').value = event.prompt;
          autoGrow($('#' + which + '-prompt'));
        }
      }
      $('#' + which + '-save').disabled = !event.zip;
      const stopped = (event.warnings || []).includes('Stopped.');
      setRunning(which, false, stopped ? 'Stopped.' : event.warnings?.length ? 'Finished, with a few skips.' : 'Finished.');
      $('#' + which + '-status-detail').textContent = stopped && !Object.keys(event.results || {}).length
        ? 'Nothing was saved. The model stopped at the current tile.'
        : event.output_dir || 'Tags are in the output folder.';
      (event.warnings || []).slice(0, 3).forEach(warning => toast(warning, true));
      if (!(event.warnings || []).length) toast(which === 'caption' ? 'Captions finished.' : which === 'ground' ? 'Grounding finished.' : which === 'clothes' ? 'Segmentation finished.' : which === 'upscale' ? 'Upscaling finished.' : 'Tagging finished.');
      if (which === 'upscale') {
        renderUpscaleQueue();
        if (upscaleState.view === 'workflow') renderWorkflow();
      }
      state && refreshReady();
      if (findOpen()) runFind($('#find-input').value);
    }
    if (event.phase === 'error') {
      setRunning(which, false, 'Something stopped the run.');
      $('#' + which + '-status-detail').textContent = event.message || 'Try again.';
      toast(event.message || 'Tagging failed.', true);
    }
  }

  function startProgressPolling() {
    const poll = async () => {
      if (progressBusy) return;
      progressBusy = true;
      try {
        const response = await fetch('/api/progress?since=' + progressSince);
        if (response.ok) {
          const data = await response.json();
          (data.events || []).forEach(event => {
            if (event.id) progressSince = Math.max(progressSince, event.id);
            onProgress(event);
          });
          if (data.last != null) progressSince = Math.max(progressSince, data.last);
        }
      } catch { /* The next tick can try again. */ }
      finally { progressBusy = false; }
    };
    setInterval(poll, 900);
  }

  async function refreshReady() {
    try {
      const next = await call('get_state');
      state.wd_models = next.wd_models;
      state.pixai_models = next.pixai_models;
      state.clothes_models = next.clothes_models || state.clothes_models;
      state.upscale_models = next.upscale_models || state.upscale_models;
      const current = $('#tag-model').value;
      const second = $('#tag-model-2').value;
      fillSelect($('#tag-model'), state.wd_models, current);
      fillSelect($('#tag-model-2'), [{id: 'None', label: 'None'}, ...state.wd_models], second);
      noteModel();
      noteClothesModel();
      noteUpscaleModel();
      updateUpscaleMemory();
    } catch { /* The badges can wait until the next open. */ }
  }

  let saveChain = Promise.resolve();

  function savePref(key, value) {
    const run = async () => {
      try {
        const response = await call('set_preference', key, value);
        if (response?.preferences) {
          state.preferences = response.preferences;
          if (response.server) state.server = response.server;
          applyPreferences();
          if (key === 'tab_order' || key === 'tab_layout' || key === 'right_tabs' || key === 'sidebars_hidden' || key === 'left_hidden' || key === 'right_hidden' || key === 'tabbar_hidden') renderTabs();
          if (key === 'server' || key === 'server_port') updateServerInfo(state.server || {});
        }
        return response;
      } catch (error) {
        toast(error.message, true);
        return null;
      }
    };
    saveChain = saveChain.then(run, run);
    return saveChain;
  }

  function bindRange(id, key) {
    const input = $('#' + id);
    if (!input) return;
    input.addEventListener('input', () => setRange(id, input.value));
    input.addEventListener('change', () => savePref(key, Number(input.value)));
  }

  function bindSettingRange(id, key, labelId) {
    const input = $('#' + id);
    if (!input) return;
    const label = labelId ? $('#' + labelId) : null;
    input.addEventListener('input', () => { if (label) label.textContent = input.value; });
    input.addEventListener('change', () => savePref(key, Number(input.value)));
  }

  // ---------------------------------------------------------------- uploads
  async function pasteInto(which) {
    if (webMode) {
      try {
        if (navigator.clipboard?.read) {
          const items = await navigator.clipboard.read();
          const files = [];
          for (const item of items) {
            for (const type of item.types) {
              if (!type.startsWith('image/')) continue;
              const blob = await item.getType(type);
              files.push(new File([blob], 'clipboard.' + (type.split('/')[1] || 'png'), {type}));
            }
          }
          if (files.length) { await uploadFiles(which, files); return; }
        }
      } catch { /* The browser may ask for permission. */ }
      toast('Use Ctrl+V here, or Add images.', true);
      return;
    }
    const payload = await call('paste_media', which);
    absorb(which, payload);
  }

  async function uploadFont(file) {
    if (!file) return;
    const response = await fetch('/api/font', {
      method: 'POST',
      headers: {'Content-Type': 'application/octet-stream', 'X-Filename': encodeURIComponent(file.name || 'font.ttf')},
      body: file,
    });
    const payload = await response.json();
    if (payload?.ok) {
      state.preferences = payload.preferences;
      applyFont(payload.font);
      toast('Font updated.');
    } else {
      toast(payload?.error || 'Could not use that font.', true);
    }
  }

  async function uploadWallpaper(file) {
    if (!file) return;
    const response = await fetch('/api/wallpaper', {
      method: 'POST',
      headers: {'Content-Type': file.type || 'application/octet-stream', 'X-Filename': encodeURIComponent(file.name || 'wallpaper.jpg')},
      body: file,
    });
    const payload = await response.json();
    if (payload?.ok) {
      state.preferences = payload.preferences;
      wallpaperInfo = payload.wallpaper;
      await afterWallpaperChange();
      toast('Wallpaper updated.');
    } else {
      toast(payload?.error || 'Could not use that image.', true);
    }
  }

  async function chooseWallpaper() {
    if (webMode) {
      pickWebFile('image/*', file => uploadWallpaper(file));
      return;
    }
    try {
      const response = await call('pick_wallpaper');
      if (response?.ok) {
        state.preferences = response.preferences;
        wallpaperInfo = response.wallpaper;
        await afterWallpaperChange();
        toast('Wallpaper updated.');
      } else if (response?.error) {
        toast(response.error, true);
      }
    } catch (error) { toast(error.message, true); }
  }

  async function clearWallpaper() {
    try {
      const response = await call('clear_wallpaper');
      if (response?.ok) {
        state.preferences = response.preferences;
        wallpaperInfo = response.wallpaper || {url: ''};
        await afterWallpaperChange();
        toast('Wallpaper removed.');
      }
    } catch (error) { toast(error.message, true); }
  }

  async function chooseFont() {
    if (webMode) {
      pickWebFile('.ttf,.otf,.woff,.woff2', file => uploadFont(file));
      return;
    }
    try {
      const response = await call('pick_font');
      if (response?.ok) {
        state.preferences = response.preferences;
        applyFont(response.font);
        toast('Font updated.');
      } else if (response?.error) {
        toast(response.error, true);
      }
    } catch (error) { toast(error.message, true); }
  }

  async function clearFont() {
    try {
      const response = await call('clear_font');
      if (response?.ok) {
        state.preferences = response.preferences;
        applyFont(response.font);
        toast('Using the default font.');
      }
    } catch (error) { toast(error.message, true); }
  }

  async function clearPage(which) {
    const key = galleryKey(which);
    galleries[key] = [];
    selected[key] = null;
    lastClicked[key] = null;
    results[key] = {};
    if (key === 'comfy') {
      comfyNodes = [];
      Object.keys(comfyBrief).forEach(item => delete comfyBrief[item]);
      comfyDetail.clear();
    }
    for (const cacheKey of [...jsonCache.keys()]) if (cacheKey.startsWith(`${key}:`)) jsonCache.delete(cacheKey);
    await call('clear_gallery', key);
    renderGallery(key);
    renderMetaGallery();
    if (key === 'comfy') selectImage(null);
    else if (key === 'caption') showCaption(null);
    else if (key === 'clothes') {
      clothesRenderToken++;
      clearTimeout(clothesRenderTimer);
      showClothes(null);
      resetClothesDock();
    }
    else showResult(key, null);
    if (key === 'upscale') {
      renderUpscaleQueue();
      upscaleState.sourceUrl = '';
      upscaleState.sourceId = '';
      upscalePreviewCache.clear();
      const status = $('#upscale-status');
      const detail = $('#upscale-status-detail');
      if (status) status.textContent = 'Ready when you are.';
      if (detail) detail.textContent = 'Add an image, choose a recipe, then upscale it.';
      const save = $('#upscale-save');
      if (save) save.disabled = true;
      const progress = $('#upscale-progress');
      if (progress) progress.hidden = true;
    }
  }

  async function saveZip(which) {
    if (webMode) {
      try {
        const response = await fetch('/api/zip?page=' + encodeURIComponent(which));
        if (!response.ok) {
          let message = await response.text();
          try { message = JSON.parse(message).error || message; } catch { /* Plain text is fine. */ }
          toast(message, true);
          return;
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `MultiTagger-${which}.zip`;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
        toast('Saved the zip.');
      } catch (error) { toast(error.message, true); }
      return;
    }
    try {
      const response = await call('save_zip', which);
      if (response?.ok) toast('Saved the zip.');
      else if (response?.error) toast(response.error, true);
    } catch (error) { toast(error.message, true); }
  }

  async function makePrompt(which) {
    promptTarget = which;
    const field = which === 'tag' ? $('#tag-field-list') : $('#pixai-field-combined');
    const text = field?.value || results[which][selected[which]]?.prompt_source || '';
    if (!text.trim()) return toast('Tag an image first.', true);
    try {
      const response = await call('create_prompt', {text, style: $('#' + which + '-style').value});
      if (!response?.ok) toast(response?.error || 'Could not start the prompt.', true);
      else {
        $('#' + which + '-status') && ($('#' + which + '-status').textContent = 'Writing a prompt…');
        toast('The prompt model downloads only if it is not already here.');
      }
    } catch (error) { toast(error.message, true); }
  }

  function openLinkDialog(which) {
    linkTarget = which;
    $('#link-input').value = '';
    $('#link-status').textContent = '';
    $('#link-submit').disabled = false;
    autoGrow($('#link-input'));
    $('#link-dialog').showModal();
    setTimeout(() => $('#link-input').focus({preventScroll: true}), 30);
  }

  async function submitLinks() {
    if (!linkTarget) return;
    const text = $('#link-input').value;
    if (!text.trim()) {
      $('#link-status').textContent = 'Paste at least one link.';
      return;
    }
    const submit = $('#link-submit');
    submit.disabled = true;
    $('#link-status').textContent = 'Downloading…';
    try {
      const payload = await call('add_urls', linkTarget, text);
      absorb(linkTarget, payload);
      const added = payload.items?.length || 0;
      const warnings = payload.warnings || [];
      if (added) {
        $('#link-dialog').close();
        toast(added === 1 ? 'Image added.' : `${added} images added.`);
      } else {
        $('#link-status').textContent = warnings[0] || 'No images were added.';
      }
    } catch (error) {
      $('#link-status').textContent = error.message;
    } finally {
      submit.disabled = false;
    }
  }

  // --------------------------------------------------------------- bindings
  function bindMetaDrop() {
    const zones = [$('#page-meta')].filter(Boolean);
    if (!zones.length) return;
    const hasFiles = event => [...(event.dataTransfer?.types || [])].includes('Files');
    zones.forEach(zone => {
      if (zone.dataset.dropBound) return;
      zone.dataset.dropBound = '1';
      const clear = () => zone.classList.remove('is-dropping');
      zone.addEventListener('dragover', event => {
        if (!hasFiles(event)) return;
        event.preventDefault();
        zone.classList.add('is-dropping');
      });
      zone.addEventListener('dragleave', event => {
        if (event.relatedTarget && zone.contains(event.relatedTarget)) return;
        clear();
      });
      zone.addEventListener('drop', event => {
        if (!hasFiles(event)) return;
        event.preventDefault();
        clear();
        const files = [...(event.dataTransfer?.files || [])];
        if (!files.length) return;
        if (webMode) {
          uploadFiles('comfy', files);
          return;
        }
        toast('The desktop window cannot read a dropped path. Use Add images.', true);
      });
    });
  }

  function bindUpscaleDrop() {
    const page = $('#page-upscale');
    if (!page) return;
    const overlay = $('#upscale-drop');
    const hasFiles = event => [...(event.dataTransfer?.types || [])].includes('Files');
    let depth = 0;
    page.addEventListener('dragenter', event => {
      if (!hasFiles(event)) return;
      depth += 1;
      if (overlay) overlay.hidden = false;
    });
    page.addEventListener('dragover', event => {
      if (!hasFiles(event)) return;
      event.preventDefault();
    });
    page.addEventListener('dragleave', () => {
      depth = Math.max(0, depth - 1);
      if (!depth && overlay) overlay.hidden = true;
    });
    page.addEventListener('drop', event => {
      if (!hasFiles(event)) return;
      event.preventDefault();
      depth = 0;
      if (overlay) overlay.hidden = true;
      const files = [...(event.dataTransfer?.files || [])];
      if (!files.length) return;
      if (webMode) {
        uploadFiles('upscale', files);
        return;
      }
      toast('The desktop window cannot read a dropped path. Use Add images.', true);
    });
  }

  function onClick(event) {
    if (tabDragged) {
      tabDragged = false;
      if (!event.target.closest('#panel-menu')) closePanelMenu();
      return;
    }
    if (!event.target.closest('#panel-menu')) closePanelMenu();
    const chromePart = event.target.closest('[data-toggle-chrome]');
    if (chromePart) {
      toggleChromePart(chromePart.dataset.toggleChrome);
      return;
    }
    const revealPart = event.target.closest('[data-reveal-chrome]');
    if (revealPart) {
      toggleChromePart(revealPart.dataset.revealChrome);
      return;
    }
    if (event.target.closest('[data-chrome-toggle]')) {
      toggleChrome();
      return;
    }
    const tabMove = event.target.closest('[data-tab-move]');
    if (tabMove) {
      moveTabTo(tabMove);
      return;
    }
    const nav = event.target.closest('.nav-item[data-page]');
    if (nav) {
      changePage(nav.dataset.page);
      return;
    }
    const resetLayout = event.target.closest('[data-reset-layout]');
    if (resetLayout) {
      requestReset(resetLayout, () => resetPanelLayout(resetLayout.dataset.resetLayout));
      return;
    }
    const remove = event.target.closest('[data-remove]');
    if (remove) {
      event.stopPropagation();
      const thumb = remove.closest('.thumb');
      const host = galleryKey(thumb.parentElement.id.replace('-gallery', ''));
      const gone = remove.dataset.remove;
      galleries[host] = galleries[host].filter(item => item.id !== gone);
      if (selected[host] === gone) selected[host] = galleries[host][0]?.id || null;
      if (lastClicked[host] === gone) lastClicked[host] = null;
      comfyDetail.delete(gone);
      delete comfyBrief[gone];
      delete groundCaptions[gone];
      delete results.ground[gone];
      delete results.clothes[gone];
      for (const key of [...jsonCache.keys()]) if (key.includes(`:${gone}:`)) jsonCache.delete(key);
      call('remove_item', host, gone);
      renderGallery(host);
      renderMetaGallery();
      if (host === 'comfy') selectImage(selected.comfy);
      else if (host === 'ground') showGround(selected.ground);
      else if (host === 'clothes') {
        showClothes(selected.clothes);
        if (!galleries.clothes.length) resetClothesDock();
      }
      else if (selected[host]) showResult(host, selected[host]);
      return;
    }
    const historyCopy = event.target.closest('[data-history-copy]');
    if (historyCopy) {
      copyHistoryField(historyCopy.dataset.historyCopy);
      return;
    }
    const historySource = event.target.closest('[data-history-source]');
    if (historySource) {
      event.preventDefault();
      openHistorySource(historySource.dataset.historySource);
      return;
    }
    const historySourceCopy = event.target.closest('[data-history-source-copy]');
    if (historySourceCopy) {
      copyToClipboard(historySourceCopy.dataset.historySourceCopy).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const historyRate = event.target.closest('[data-history-rate]');
    if (historyRate) {
      rateHistory(historyRate.dataset.historyRate);
      return;
    }
    const historyRun = event.target.closest('[data-history-run]');
    if (historyRun) {
      openHistoryFolder(historyRun.dataset.historyRun);
      return;
    }
    const thumb = event.target.closest('.thumb');
    if (thumb) {
      const host = galleryKey(thumb.parentElement.id.replace('-gallery', ''));
      const id = thumb.dataset.id;
      const again = lastClicked[host] === id;
      lastClicked[host] = id;
      if (again) {
        openPreview(host, id);
        return;
      }
      if (host === 'history') selectHistory(id);
      else if (host === 'comfy') selectImage(id);
      else if (host === 'caption') showCaption(id);
      else if (host === 'ground') showGround(id);
      else if (host === 'clothes') showClothes(id);
      else showResult(host, id);
      return;
    }
    const jsonTab = event.target.closest('[data-json]');
    if (jsonTab) {
      comfyJsonWhich = jsonTab.dataset.json;
      $$('#meta-json-tabs button').forEach(button => button.setAttribute('aria-selected', String(button === jsonTab)));
      showMetaJson(selected.comfy);
      return;
    }
    const stage = event.target.closest('#meta-stage');
    if (stage && selected.comfy) {
      openPreview('meta', selected.comfy);
      return;
    }
    const copy = event.target.closest('[data-copy]');
    if (copy) {
      const box = $('#' + copy.dataset.copy);
      copyToClipboard(box?.value || '').then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const copyText = event.target.closest('[data-copy-text]');
    if (copyText) {
      const box = copyText.parentElement.nextElementSibling;
      copyToClipboard(box?.value || '').then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const copyValue = event.target.closest('[data-copy-value]');
    if (copyValue) {
      copyToClipboard(copyValue.dataset.copyValue || '').then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const copyFrom = event.target.closest('[data-copy-value-from]');
    if (copyFrom) {
      const host = $('#' + copyFrom.dataset.copyValueFrom);
      let text = '';
      if (host) {
        if (host.tagName === 'DL') {
          text = $$(':scope > div[data-origin], :scope > div', host).map(row => {
            const label = row.querySelector('dt')?.textContent || '';
            const value = row.querySelector('dd')?.textContent || '';
            return label && value ? `${label}: ${value}` : '';
          }).filter(Boolean).join('\n');
        } else {
          text = $$('.comfy-row', host).map(row => row.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean).join('\n');
        }
      }
      if (!text) { toast('Nothing to copy yet.', true); return; }
      copyToClipboard(text).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const copyUrl = event.target.closest('[data-copy-url]');
    if (copyUrl) {
      copyToClipboard(copyUrl.dataset.copyUrl).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
      return;
    }
    const findResult = event.target.closest('[data-find-index]');
    if (findResult) {
      focusFind(Number(findResult.dataset.findIndex));
      return;
    }
    const menuButton = event.target.closest('[data-menu]');
    if (menuButton) {
      panelMenuAction(menuButton.dataset.menu);
      return;
    }
    if (!event.target.closest('#panel-menu')) closePanelMenu();
  }

  function bind() {
    $$('[data-window]').forEach(button => button.addEventListener('click', () => {
      if (webMode) return;
      call('window_action', button.dataset.window).catch(error => toast(error.message, true));
    }));
    $('#toggle-theme').addEventListener('click', () => {
      const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      if (state) state.preferences.theme = next;
      savePref('theme', next);
    });
    $$('input[name=theme]').forEach(input => input.addEventListener('change', () => savePref('theme', input.value)));
    $$('input[name=tab_layout]').forEach(input => input.addEventListener('change', () => savePref('tab_layout', input.value)));
    $('#layout-editing')?.addEventListener('change', event => {
      if (!event.target.checked) closePanelMenu();
      savePref('layout_editing', event.target.checked);
    });
    $('#tips-enabled')?.addEventListener('change', event => {
      savePref('tips', event.target.checked);
      if (event.target.checked) startTipRotation(); else restoreTips();
    });
    $('#reset-tab-order')?.addEventListener('click', event => requestReset(event.currentTarget, () => {
      const order = PAGES.map(item => item.id);
      savePref('tab_order', order).then(() => savePref('right_tabs', []));
      toast('Tab order reset.');
    }));
    $('#reset-all-layouts')?.addEventListener('click', event => requestReset(event.currentTarget, resetAllLayouts));

    $('#color-options').addEventListener('change', async event => {
      if (event.target.name !== 'color') return;
      if (event.target.value === 'custom') {
        colorIntent = 'custom';
        await setCustomColor($('#color-hex').value || state.preferences.custom_color || '#c71585');
      } else {
        colorIntent = event.target.value;
        if (state.preferences.wallpaper_auto_color) await savePref('wallpaper_auto_color', false);
        await savePref('color', event.target.value);
      }
    });
    $('#custom-color')?.addEventListener('input', event => setColorFields(event.target.value, true));
    $('#custom-color')?.addEventListener('change', event => setCustomColor(event.target.value));
    $('#color-hex')?.addEventListener('change', event => {
      let value = event.target.value.trim();
      if (!value.startsWith('#')) value = '#' + value;
      if (/^#[0-9a-f]{6}$/i.test(value)) setCustomColor(value.toLowerCase());
      else { toast('Use a HEX color like #C71585.', true); applyColorScheme(); }
    });
    $('#color-rgb')?.addEventListener('change', event => {
      const parts = event.target.value.split(/[,\s]+/).filter(Boolean).map(Number);
      if (parts.length === 3 && parts.every(number => Number.isFinite(number) && number >= 0 && number <= 255)) {
        setCustomColor(rgbToHex({r: parts[0], g: parts[1], b: parts[2]}));
      } else {
        toast('Use RGB values like 199, 21, 133.', true);
        applyColorScheme();
      }
    });

    $('#motion-select').addEventListener('change', async event => {
      const response = await savePref('motion', event.target.value);
      if (response?.ok !== false) animatePageMotion(page);
    });
    $('#tag-model').addEventListener('change', event => { savePref('wd_model', event.target.value); noteModel(); });
    $('#tag-model-2').addEventListener('change', event => savePref('wd_model2', event.target.value));
    $('#pixai-model').addEventListener('change', async event => {
      const value = event.target.value;
      const model = (state?.pixai_models || []).find(item => item.id === value);
      if (model) {
        await savePref('pixai_general', model.general);
        await savePref('pixai_character', model.character);
      }
      await savePref('pixai_model', value);
      if (!results.pixai[selected.pixai]) showResult('pixai', selected.pixai);
    });
    $('#caption-model').addEventListener('change', event => {
      savePref('caption_model', event.target.value);
      noteCaptionModel();
    });
    $('#caption-prompt').addEventListener('change', event => {
      savePref('caption_prompt', event.target.value);
      if (event.target.value === 'Custom') $('#caption-request').focus();
    });
    $('#caption-request').addEventListener('change', event => savePref('caption_request', event.target.value));
    $('#caption-temperature').addEventListener('input', event => {
      $('#caption-temperature-value').textContent = Number(event.target.value).toFixed(2);
    });
    $('#caption-temperature').addEventListener('change', event => savePref('caption_temperature', Number(event.target.value)));
    $('#caption-tokens').addEventListener('input', event => {
      $('#caption-tokens-value').textContent = event.target.value;
    });
    $('#caption-tokens').addEventListener('change', event => savePref('caption_tokens', Number(event.target.value)));
    $('#ground-quantize').addEventListener('change', event => {
      savePref('ground_quantize', event.target.value);
      noteGroundModel();
    });
    $('#ground-edge').addEventListener('change', event => savePref('ground_edge', Number(event.target.value)));
    $('#ground-tokens').addEventListener('input', event => {
      $('#ground-tokens-value').textContent = event.target.value;
    });
    $('#ground-tokens').addEventListener('change', event => savePref('ground_tokens', Number(event.target.value)));
    $('#ground-recaption').addEventListener('change', event => savePref('ground_recaption', event.target.checked));
    $('#ground-boxes').addEventListener('click', () => setGroundToggle('boxes'));
    $('#ground-labels').addEventListener('click', () => setGroundToggle('labels'));
    $('#clothes-model').addEventListener('change', event => {
      savePref('clothes_model', event.target.value);
      noteClothesModel();
      renderClothesCategories(selected.clothes);
      renderClothesLegend(selected.clothes);
    });
    $('#clothes-background').addEventListener('change', event => {
      savePref('clothes_background', event.target.value);
      if (clothesResult(selected.clothes)) renderClothesStage(selected.clothes);
    });
    $('#clothes-edge').addEventListener('input', event => {
      const label = $('#clothes-edge-value');
      if (label) label.textContent = `${event.target.value} px`;
    });
    $('#clothes-edge').addEventListener('change', event => savePref('clothes_edge', Number(event.target.value)));
    $('#clothes-categories').addEventListener('change', event => {
      const input = event.target.closest('[data-clothes-cat]');
      if (!input) return;
      const key = clothesModelKey();
      const spec = clothesSpec(key);
      const chosen = new Set(clothesSelectionFor(key));
      if (input.checked) chosen.add(input.dataset.clothesCat);
      else chosen.delete(input.dataset.clothesCat);
      setClothesSelection(key, [...chosen]);
      const count = $('#clothes-cat-count');
      if (count && spec) count.textContent = `${chosen.size} of ${(spec.categories || []).length} ticked`;
      const result = clothesResult(selected.clothes);
      if (!result || result.model === key) scheduleClothesRender();
    });
    $('#clothes-views').addEventListener('click', event => {
      const button = event.target.closest('[data-clothes-view]');
      if (button) setClothesView(button.dataset.clothesView);
    });
    $('#clothes-pick-clothing').addEventListener('click', () => pickClothes('clothing'));
    $('#clothes-pick-all').addEventListener('click', () => pickClothes('all'));
    $('#clothes-pick-none').addEventListener('click', () => pickClothes('none'));
    $('#clothes-pick-detected').addEventListener('click', () => pickClothes('detected'));
    $('#ground-write').addEventListener('click', () => writeGroundCaption());
    $('#ground-one').addEventListener('click', () => {
      if (!selected.ground) return toast('Pick an image first.', true);
      start('ground', [selected.ground]);
    });
    $('#ground-caption-text').addEventListener('input', event => {
      if (selected.ground) groundCaptions[selected.ground] = event.target.value;
      autoGrow(event.target);
    });
    $('#ground-copy-words').addEventListener('click', () => {
      const text = groundPhraseList(selected.ground);
      if (!text) return toast('Nothing to copy yet.', true);
      copyToClipboard(text).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
    });
    ['#ground-stage', '#ground-words'].forEach(selector => {
      const host = $(selector);
      if (!host) return;
      host.addEventListener('pointerover', event => {
        const target = event.target.closest('[data-phrase]');
        setGroundHot(target ? Number(target.dataset.phrase) : groundPinned);
      });
      host.addEventListener('pointerleave', () => setGroundHot(groundPinned));
      host.addEventListener('click', event => {
        const target = event.target.closest('[data-phrase]');
        if (!target) {
          groundPinned = -1;
          setGroundHot(-1);
          return;
        }
        const index = Number(target.dataset.phrase);
        groundPinned = groundPinned === index ? -1 : index;
        setGroundHot(groundPinned === -1 ? index : groundPinned);
      });
    });
    bindRange('tag-general', 'wd_general');
    bindRange('tag-character', 'wd_character');
    bindRange('pixai-general', 'pixai_general');
    bindRange('pixai-character', 'pixai_character');
    $('#tag-general-mcut').addEventListener('change', event => savePref('wd_general_mcut', event.target.checked));
    $('#tag-character-mcut').addEventListener('change', event => savePref('wd_character_mcut', event.target.checked));
    $('#tag-merge').addEventListener('change', event => savePref('wd_merge', event.target.checked));
    $('#tag-prepend').addEventListener('change', event => savePref('wd_prepend', event.target.value));
    $('#tag-append').addEventListener('change', event => savePref('wd_append', event.target.value));
    $('#tag-style').addEventListener('change', event => savePref('wd_style', event.target.value));
    $('#pixai-style').addEventListener('change', event => savePref('pixai_style', event.target.value));
    $('#tag-auto').addEventListener('change', event => savePref('wd_auto', event.target.checked));
    $('#pixai-auto').addEventListener('change', event => savePref('pixai_auto', event.target.checked));

    $('#wallpaper-pick')?.addEventListener('click', chooseWallpaper);
    $('#wallpaper-clear')?.addEventListener('click', clearWallpaper);
    $('#wallpaper-fit')?.addEventListener('change', event => {
      if (wallpaperInfo) wallpaperInfo.fit = event.target.value;
      savePref('wallpaper_fit', event.target.value);
      applyWallpaperStyles();
    });
    bindSettingRange('wallpaper-blur', 'wallpaper_blur', 'wallpaper-blur-value');
    bindSettingRange('wallpaper-dim', 'wallpaper_dim', 'wallpaper-dim-value');
    $('#wallpaper-auto-color')?.addEventListener('change', async event => {
      await savePref('wallpaper_auto_color', event.target.checked);
      if (event.target.checked && wallpaperInfo?.url) wallpaperAccent = await extractAccent(wallpaperInfo.url);
      applyColorScheme();
    });
    bindSettingRange('transparency', 'transparency', 'transparency-value');
    bindSettingRange('tab-transparency', 'tab_transparency', 'tab-transparency-value');

    $('#server-enabled')?.addEventListener('change', async event => {
      const response = await savePref('server', event.target.checked);
      if (response?.server) updateServerInfo(response.server);
    });
    $('#default-tab')?.addEventListener('change', async event => {
      const chosen = event.target.value;
      const response = await savePref('default_tab', chosen);
      if (response?.ok) toast(chosen === 'first' ? 'Default tab follows the first tab in your main sidebar.' : `Default tab set to ${PAGE_LABELS[chosen] || chosen}.`);
      else applyPreferences();
    });
    $('#browser-only')?.addEventListener('change', async event => {
      const response = await savePref('browser_only', event.target.checked);
      if (response?.ok) toast(event.target.checked ? 'Next launch opens in the browser.' : 'Next launch opens the app window.');
    });
    $('#open-browser')?.addEventListener('change', async event => {
      const response = await savePref('open_browser', event.target.checked);
      if (response?.ok) toast(event.target.checked ? 'Browser mode will open your browser.' : 'Browser mode will start quietly. Open its address yourself.');
    });
    $('#server-apply')?.addEventListener('click', async () => {
      const port = parseInt($('#server-port').value, 10);
      if (!Number.isFinite(port) || port < 1024 || port > 65535) {
        toast('Use a port between 1024 and 65535.', true);
        return;
      }
      const response = await savePref('server_port', port);
      if (response?.server) updateServerInfo(response.server);
    });

    $('#tag-add').addEventListener('click', () => addFiles('tag').catch(error => toast(error.message, true)));
    $('#pixai-add').addEventListener('click', () => addFiles('pixai').catch(error => toast(error.message, true)));
    $('#caption-add').addEventListener('click', () => addFiles('caption').catch(error => toast(error.message, true)));
    $('#ground-add').addEventListener('click', () => addFiles('ground').catch(error => toast(error.message, true)));
    $('#clothes-add').addEventListener('click', () => addFiles('clothes').catch(error => toast(error.message, true)));
    $('#meta-add').addEventListener('click', () => addFiles('comfy').catch(error => toast(error.message, true)));
    $('#tag-paste').addEventListener('click', () => pasteInto('tag').catch(error => toast(error.message, true)));
    $('#pixai-paste').addEventListener('click', () => pasteInto('pixai').catch(error => toast(error.message, true)));
    $('#caption-paste').addEventListener('click', () => pasteInto('caption').catch(error => toast(error.message, true)));
    $('#ground-paste').addEventListener('click', () => pasteInto('ground').catch(error => toast(error.message, true)));
    $('#clothes-paste').addEventListener('click', () => pasteInto('clothes').catch(error => toast(error.message, true)));
    $('#meta-paste')?.addEventListener('click', () => pasteInto('comfy').catch(error => toast(error.message, true)));
    $('#tag-link').addEventListener('click', () => openLinkDialog('tag'));
    $('#pixai-link').addEventListener('click', () => openLinkDialog('pixai'));
    $('#caption-link').addEventListener('click', () => openLinkDialog('caption'));
    $('#ground-link').addEventListener('click', () => openLinkDialog('ground'));
    $('#clothes-link').addEventListener('click', () => openLinkDialog('clothes'));
    $('#meta-link').addEventListener('click', () => openLinkDialog('comfy'));
    $('#meta-clear')?.addEventListener('click', () => clearPage('comfy').catch(error => toast(error.message, true)));
    $('#meta-node-filter')?.addEventListener('input', renderNodeRows);
    $('#meta-only-active')?.addEventListener('change', event => {
      comfyOnlyActive = event.target.checked;
      const detail = comfyDetail.get(selected.comfy);
      if (detail) renderLoraRows(detail.loras || []);
    });
    $('#meta-json-copy')?.addEventListener('click', () => {
      const text = $('#meta-json')?.value || '';
      if (!text.trim()) { toast('Nothing to copy yet.', true); return; }
      copyToClipboard(text).then(() => toast('Copied.')).catch(() => toast('Could not copy.', true));
    });
    $('#meta-json-save')?.addEventListener('click', () => saveMetaJson().catch(error => toast(error.message, true)));
    $('#meta-stage')?.addEventListener('keydown', event => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      if (!selected.comfy) return;
      event.preventDefault();
      openPreview('meta', selected.comfy);
    });
    $('#link-close').addEventListener('click', () => $('#link-dialog').close());
    $('#link-cancel').addEventListener('click', () => $('#link-dialog').close());
    $('#link-submit').addEventListener('click', submitLinks);
    $('#link-input').addEventListener('keydown', event => {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        submitLinks();
      }
    });
    $('#font-pick').addEventListener('click', chooseFont);
    $('#font-clear').addEventListener('click', clearFont);
    $('#preview-close').addEventListener('click', closePreview);
    $('#preview-prev').addEventListener('click', () => stepPreview(-1));
    $('#preview-next').addEventListener('click', () => stepPreview(1));
    $('#preview-dialog').addEventListener('close', () => {
      previewState = null;
      previewToken++;
    });
    $('#preview-dialog').addEventListener('click', event => {
      if (event.target === $('#preview-dialog')) closePreview();
    });
    $('#tag-clear').addEventListener('click', () => clearPage('tag'));
    $('#pixai-clear').addEventListener('click', () => clearPage('pixai'));
    $('#caption-clear').addEventListener('click', () => clearPage('caption'));
    $('#ground-clear').addEventListener('click', () => {
      Object.keys(groundCaptions).forEach(key => delete groundCaptions[key]);
      Object.keys(results.ground).forEach(key => delete results.ground[key]);
      groundPinned = -1;
      clearPage('ground');
      showGround(null);
    });
    $('#clothes-clear').addEventListener('click', () => clearPage('clothes'));
    $('#tag-start').addEventListener('click', () => start('tag'));
    $('#pixai-start').addEventListener('click', () => start('pixai'));
    $('#caption-start').addEventListener('click', () => start('caption'));
    $('#ground-start').addEventListener('click', () => start('ground'));
    $('#clothes-start').addEventListener('click', () => start('clothes'));
    $('#tag-stop').addEventListener('click', () => call('stop'));
    $('#pixai-stop').addEventListener('click', () => call('stop'));
    $('#caption-stop').addEventListener('click', () => call('stop'));
    $('#ground-stop').addEventListener('click', () => call('stop'));
    $('#clothes-stop').addEventListener('click', () => call('stop'));
    $('#tag-save').addEventListener('click', () => saveZip('tag'));
    $('#pixai-save').addEventListener('click', () => saveZip('pixai'));
    $('#caption-save').addEventListener('click', () => saveZip('caption'));
    $('#ground-save').addEventListener('click', () => saveZip('ground'));
    $('#clothes-save').addEventListener('click', () => saveZip('clothes'));
    $('#tag-folder').addEventListener('click', () => openFolder('tag'));
    $('#pixai-folder').addEventListener('click', () => openFolder('pixai'));
    $('#caption-folder').addEventListener('click', () => openFolder('caption'));
    $('#ground-folder').addEventListener('click', () => openFolder('ground'));
    $('#clothes-folder').addEventListener('click', () => openFolder('clothes'));
    $('#upscale-add').addEventListener('click', () => addFiles('upscale').catch(error => toast(error.message, true)));
    $('#upscale-empty-add').addEventListener('click', () => addFiles('upscale').catch(error => toast(error.message, true)));
    $('#upscale-paste').addEventListener('click', () => pasteInto('upscale').catch(error => toast(error.message, true)));
    $('#upscale-link').addEventListener('click', () => openLinkDialog('upscale'));
    $('#upscale-clear').addEventListener('click', () => clearPage('upscale'));
    $('#upscale-start').addEventListener('click', () => start('upscale'));
    $('#upscale-stop').addEventListener('click', () => {
      const detail = $('#upscale-status-detail');
      if (detail) detail.textContent = 'Stopping after the current tile…';
      call('stop').catch(error => toast(error.message, true));
    });
    $('#upscale-save').addEventListener('click', () => saveZip('upscale'));
    $('#upscale-folder').addEventListener('click', () => openFolder('upscale'));
    $('#upscale-views').addEventListener('click', event => {
      const button = event.target.closest('[data-upscale-view]');
      if (button) setUpscaleView(button.dataset.upscaleView);
    });
    $('#upscale-stage-modes').addEventListener('click', event => {
      const button = event.target.closest('[data-stage-mode]');
      if (button) setUpscaleStageMode(button.dataset.stageMode);
    });
    $('#upscale-scale').addEventListener('click', event => {
      const button = event.target.closest('[data-scale]');
      if (!button) return;
      setUpscaleScale(Number(button.dataset.scale), true);
      if (upscaleState.view === 'workflow') renderWorkflow();
    });
    $('#upscale-creativity').addEventListener('input', () => {
      updateUpscaleHints();
      if (upscaleState.view === 'workflow') renderWorkflow();
    });
    $('#upscale-creativity').addEventListener('change', event => savePref('upscale_creativity', Number(event.target.value)));
    $('#upscale-presets').addEventListener('click', event => {
      const button = event.target.closest('[data-upscale-preset]');
      if (!button) return;
      applyUpscalePreset(button.dataset.upscalePreset);
      if (upscaleState.view === 'workflow') renderWorkflow();
    });
    $('#upscale-reset-recipe').addEventListener('click', resetUpscaleRecipe);
    $('#upscale-overlap').addEventListener('input', updateUpscaleHints);
    $('#upscale-overlap').addEventListener('change', event => savePref('upscale_overlap', Number(event.target.value)));
    $('#upscale-tile-batch').addEventListener('change', event => savePref('upscale_tile_batch', Number(event.target.value)));
    $('#upscale-polish').addEventListener('input', () => {
      if (Number($('#upscale-polish').value) > 0) upscaleState.lastPolish = Number($('#upscale-polish').value);
      updateUpscaleHints();
      if (upscaleState.view === 'workflow') renderWorkflow();
    });
    $('#upscale-polish').addEventListener('change', event => savePref('upscale_polish', Number(event.target.value)));
    $('#upscale-format').addEventListener('change', event => {
      updateUpscaleHints();
      savePref('upscale_format', event.target.value);
      if (upscaleState.view === 'workflow') renderWorkflow();
    });
    $('#upscale-quality').addEventListener('input', updateUpscaleHints);
    $('#upscale-quality').addEventListener('change', event => savePref('upscale_quality', Number(event.target.value)));
    $('#upscale-max-side').addEventListener('change', event => {
      updateUpscaleHints();
      savePref('upscale_max_side', Number(event.target.value));
    });
    $('#upscale-model').addEventListener('change', event => {
      noteUpscaleModel();
      savePref('upscale_model', event.target.value);
    });
    $('#upscale-zoom-in').addEventListener('click', () => stepUpscaleZoom(1));
    $('#upscale-zoom-out').addEventListener('click', () => stepUpscaleZoom(-1));
    $('#upscale-zoom-fit').addEventListener('click', () => setUpscaleZoom(0));
    ['upscale-source-img', 'upscale-result-img'].forEach(id => {
      const image = $('#' + id);
      if (image) image.addEventListener('load', () => applyUpscaleTransform());
    });
    $('#upscale-viewer').addEventListener('dblclick', () => setUpscaleZoom(0));
    $('#upscale-viewer').addEventListener('wheel', event => {
      if (!upscaleState.sourceUrl) return;
      event.preventDefault();
      stepUpscaleZoom(event.deltaY < 0 ? 1 : -1);
    }, {passive: false});
    $('#upscale-compare').addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      event.preventDefault();
      const viewer = $('#upscale-viewer');
      const rect = viewer.getBoundingClientRect();
      const move = ev => {
        const box = upscaleImageBox();
        if (!box.width) return;
        applyUpscaleCompare((ev.clientX - rect.left - box.left) / box.width);
      };
      const end = () => {
        document.removeEventListener('pointermove', move);
        document.removeEventListener('pointerup', end);
        document.removeEventListener('pointercancel', end);
      };
      move(event);
      document.addEventListener('pointermove', move);
      document.addEventListener('pointerup', end);
      document.addEventListener('pointercancel', end);
    });
    $('#upscale-viewer').addEventListener('pointerdown', event => {
      if (event.button !== 0 || event.target.closest('#upscale-compare') || event.target.closest('button, a, input, select') || !upscaleState.sourceUrl) return;
      const viewer = $('#upscale-viewer');
      upscaleState.dragging = true;
      upscaleState.dragX = event.clientX - upscaleState.panX;
      upscaleState.dragY = event.clientY - upscaleState.panY;
      viewer.classList.add('is-panning');
      viewer.setPointerCapture?.(event.pointerId);
    });
    $('#upscale-viewer').addEventListener('pointermove', event => {
      if (!upscaleState.dragging) return;
      upscaleState.panX = event.clientX - upscaleState.dragX;
      upscaleState.panY = event.clientY - upscaleState.dragY;
      applyUpscaleTransform();
    });
    ['pointerup', 'pointercancel'].forEach(type => $('#upscale-viewer').addEventListener(type, () => {
      upscaleState.dragging = false;
      $('#upscale-viewer').classList.remove('is-panning');
    }));
    $('#upscale-queue').addEventListener('click', event => {
      const again = event.target.closest('[data-upscale-again]');
      if (again) { upscaleAgain(again.dataset.upscaleAgain); return; }
      const open = event.target.closest('[data-upscale-open]');
      if (open) {
        showUpscale(open.dataset.upscaleOpen);
        setUpscaleStageMode('compare');
      }
    });
    $('#upscale-queue-clear').addEventListener('click', () => {
      results.upscale = {};
      renderUpscaleQueue();
      showUpscale(selected.upscale);
      toast('Results cleared from this view. The files stay in outputs.');
    });
    $('#wf-presets').addEventListener('click', event => {
      const button = event.target.closest('[data-wf-preset]');
      if (!button) return;
      applyUpscalePreset(button.dataset.wfPreset);
      renderWorkflow();
    });
    $('#wf-run').addEventListener('click', () => start('upscale'));
    $('#wf-fit').addEventListener('click', () => {
      upscaleWorkflow.fit = !upscaleWorkflow.fit;
      $('#wf-fit').setAttribute('aria-pressed', String(upscaleWorkflow.fit));
      applyWorkflowFit();
    });
    $('#wf-reset').addEventListener('click', () => {
      upscaleWorkflow.positions = {};
      saveWorkflowPositions();
      renderWorkflow();
      toast('Workflow layout reset.');
    });
    let workflowPan = null;
    $('#wf-board').addEventListener('pointerdown', event => {
      if (event.pointerType !== 'mouse' || event.button !== 0 || event.target.closest('.wf-node')) return;
      const board = event.currentTarget;
      workflowPan = {id: event.pointerId, x: event.clientX, y: event.clientY, left: board.scrollLeft, top: board.scrollTop};
      board.classList.add('is-panning');
      board.setPointerCapture?.(event.pointerId);
    });
    $('#wf-board').addEventListener('pointermove', event => {
      if (!workflowPan || event.pointerId !== workflowPan.id) return;
      const board = event.currentTarget;
      board.scrollLeft = workflowPan.left - (event.clientX - workflowPan.x);
      board.scrollTop = workflowPan.top - (event.clientY - workflowPan.y);
    });
    ['pointerup', 'pointercancel'].forEach(type => $('#wf-board').addEventListener(type, event => {
      if (!workflowPan) return;
      const board = event.currentTarget;
      if (board.hasPointerCapture?.(workflowPan.id)) board.releasePointerCapture(workflowPan.id);
      workflowPan = null;
      board.classList.remove('is-panning');
    }));
    $('#wf-inspector').addEventListener('click', event => {
      const scale = event.target.closest('[data-wf-scale]');
      if (scale) {
        setUpscaleScale(Number(scale.dataset.wfScale), true);
        renderWorkflow();
        return;
      }
      const action = event.target.closest('[data-wf-action]');
      if (action) workflowAction(action.dataset.wfAction);
    });
    $('#wf-inspector').addEventListener('input', event => {
      if (event.target.id === 'wf-creativity') {
        const creativity = $('#upscale-creativity');
        if (creativity) creativity.value = event.target.value;
        updateUpscaleHints();
        const read = $('#wf-creativity-read');
        if (read) {
          const value = Number(event.target.value);
          read.textContent = `${value} · ${CREATIVITY_NAMES[value] || 'Balanced'} · t ${CREATIVITY_TIMESTEPS[upscaleScale()]?.[value] ?? ''}`;
        }
      }
      if (event.target.id === 'wf-polish') {
        const polish = $('#upscale-polish');
        if (polish) polish.value = event.target.value;
        if (Number(event.target.value) > 0) upscaleState.lastPolish = Number(event.target.value);
        updateUpscaleHints();
      }
    });
    $('#wf-inspector').addEventListener('change', event => {
      if (event.target.id === 'wf-creativity') savePref('upscale_creativity', Number(event.target.value));
      if (event.target.id === 'wf-polish') {
        const value = Number(event.target.value);
        if (value > 0) upscaleState.lastPolish = value;
        savePref('upscale_polish', value);
        renderWorkflow();
      }
      if (event.target.id === 'wf-result-format') {
        const format = $('#upscale-format');
        if (format) format.value = event.target.value;
        updateUpscaleHints();
        savePref('upscale_format', event.target.value);
      }
    });
    $('#open-models').addEventListener('click', () => openFolder('models'));
    $('#open-outputs').addEventListener('click', () => openFolder('outputs'));
    $('#refresh-gpu')?.addEventListener('click', refreshGpu);
    $('#history-refresh')?.addEventListener('click', () => loadHistory(true));
    $('#history-more')?.addEventListener('click', () => loadHistory(false));
    $('#history-search')?.addEventListener('input', event => {
      clearTimeout(historySearchTimer);
      historySearchTimer = setTimeout(() => {
        historyState.query = event.target.value;
        loadHistory(true);
      }, 280);
    });
    $('#history-filter')?.addEventListener('change', event => {
      historyState.kind = event.target.value;
      loadHistory(true);
    });
    $('#history-save-image')?.addEventListener('click', () => saveHistory('image'));
    $('#history-save-zip')?.addEventListener('click', () => saveHistory('zip'));
    $('#history-folder')?.addEventListener('click', () => openHistoryFolder(historyItem(historyState.selected)?.folder || historyState.selected));
    $('#history-copy')?.addEventListener('click', copyHistoryTags);
    $('#tag-prompt-btn').addEventListener('click', () => makePrompt('tag'));
    $('#pixai-prompt-btn').addEventListener('click', () => makePrompt('pixai'));
    $('#find-open')?.addEventListener('click', openFind);
    $('#find-open-side')?.addEventListener('click', openFind);
    $('#find-close')?.addEventListener('click', closeFind);
    $('#find-prev')?.addEventListener('click', () => stepFind(-1));
    $('#find-next')?.addEventListener('click', () => stepFind(1));
    $('#find-input')?.addEventListener('input', event => runFind(event.target.value));
    $('#find-bar .find-row')?.addEventListener('pointerdown', startFindDrag);
    document.addEventListener('pointermove', moveFindDrag, {passive: false});
    document.addEventListener('pointerup', endFindDrag);
    document.addEventListener('pointercancel', endFindDrag);
    $$('[data-account]').forEach(button => button.addEventListener('click', () => call('open_url', button.dataset.account).catch(error => toast(error.message, true))));
    bindResize();
    bindPageSwipe();
    bindMetaDrop();
    bindUpscaleDrop();
    document.addEventListener('click', onClick);
    document.addEventListener('contextmenu', event => {
      const panel = event.target.closest('.panel[data-panel]');
      if (!panel || !layoutEditing()) return;
      event.preventDefault();
      openPanelMenu(panel, event.clientX, event.clientY);
    });
    document.addEventListener('scroll', closePanelMenu, true);
    window.addEventListener('resize', () => {
      closePanelMenu();
      scheduleGrow();
      if (upscaleState.view === 'workflow') applyWorkflowFit();
      const savedFind = readFindPosition();
      if (savedFind) positionFindBar(savedFind.left, savedFind.top);
      const wide = window.innerWidth > 760;
      const crossed = wide !== tabControlsWide;
      tabControlsWide = wide;
      if (crossed || rightRailOpen() !== document.body.classList.contains('has-right-tabs')) renderTabs();
      updateChromeToggle();
    });
    document.addEventListener('paste', event => {
      const target = page === 'meta' ? 'comfy' : page;
      if (!['tag', 'pixai', 'caption', 'ground', 'clothes', 'upscale', 'comfy'].includes(target)) return;
      if (event.target.matches('input, textarea')) return;
      if ($('#preview-dialog').open || $('#link-dialog').open) return;
      if (webMode) {
        const files = [...(event.clipboardData?.files || [])];
        if (files.length) {
          event.preventDefault();
          uploadFiles(target, files);
          return;
        }
        const text = event.clipboardData?.getData('text') || '';
        if (/https?:\/\//i.test(text)) {
          event.preventDefault();
          call('add_urls', target, text).then(payload => absorb(target, payload)).catch(error => toast(error.message, true));
        }
        return;
      }
      call('paste_media', target).then(payload => absorb(target, payload)).catch(error => toast(error.message, true));
    });
    document.addEventListener('input', event => autoGrow(event.target));
    document.addEventListener('keydown', event => {
      const modifier = event.ctrlKey || event.metaKey;
      if (modifier && event.key.toLowerCase() === 'f') {
        event.preventDefault();
        openFind();
        return;
      }
      if (event.key === 'Escape') {
        if (findOpen()) { event.preventDefault(); closeFind(); return; }
        if (!$('#panel-menu').hidden) { event.preventDefault(); closePanelMenu(); return; }
      }
      if (findOpen() && document.activeElement === $('#find-input')) {
        if (event.key === 'Enter') { event.preventDefault(); stepFind(event.shiftKey ? -1 : 1); return; }
        if (event.key === 'ArrowDown') { event.preventDefault(); stepFind(1); return; }
        if (event.key === 'ArrowUp') { event.preventDefault(); stepFind(-1); return; }
      }
      if (!$('#preview-dialog').open) return;
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        stepPreview(-1);
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        stepPreview(1);
      }
    });
    window.addEventListener('resize', scheduleGrow);
    themeQuery.addEventListener('change', () => { applyPreferences(); applyColorScheme(); });
  }

  async function openFolder(which) {
    if (webMode) toast('That folder opened on the PC running MultiTagger.');
    try { await call('open_folder', which); } catch (error) { toast(error.message, true); }
  }

  function bindResize() {
    if (webMode) return;
    $$('[data-resize]').forEach(handle => {
      handle.addEventListener('pointerdown', async event => {
        if (event.button !== 0) return;
        event.preventDefault();
        const edge = handle.dataset.resize;
        const scale = window.devicePixelRatio || 1;
        const startX = event.screenX * scale;
        const startY = event.screenY * scale;
        const rect = await call('window_rect');
        if (!rect?.ok) return;
        const origin = {...rect};
        let frame = 0;
        let pending = null;
        try {
          handle.setPointerCapture(event.pointerId);
        } catch { /* Pointer capture is optional. */ }
        const apply = () => {
          frame = 0;
          if (!pending) return;
          const next = pending;
          pending = null;
          call('set_window_rect', next.x, next.y, next.width, next.height).catch(() => {});
        };
        const move = ev => {
          const dx = ev.screenX * scale - startX;
          const dy = ev.screenY * scale - startY;
          let x = origin.x;
          let y = origin.y;
          let width = origin.width;
          let height = origin.height;
          if (edge.includes('e')) width += dx;
          if (edge.includes('s')) height += dy;
          if (edge.includes('w')) { x += dx; width -= dx; }
          if (edge.includes('n')) { y += dy; height -= dy; }
          if (width < 960) {
            if (edge.includes('w')) x -= 960 - width;
            width = 960;
          }
          if (height < 680) {
            if (edge.includes('n')) y -= 680 - height;
            height = 680;
          }
          pending = {x: Math.round(x), y: Math.round(y), width: Math.round(width), height: Math.round(height)};
          if (!frame) frame = requestAnimationFrame(apply);
        };
        const end = ev => {
          handle.removeEventListener('pointermove', move);
          handle.removeEventListener('pointerup', end);
          handle.removeEventListener('pointercancel', end);
          if (handle.hasPointerCapture?.(ev.pointerId)) handle.releasePointerCapture(ev.pointerId);
          if (frame) {
            cancelAnimationFrame(frame);
            frame = 0;
          }
          apply();
        };
        handle.addEventListener('pointermove', move);
        handle.addEventListener('pointerup', end);
        handle.addEventListener('pointercancel', end);
      });
    });
  }

  let booted = false;

  function apiReady() {
    // pywebview creates window.pywebview.api as an empty object first and
    // fills it with the exposed methods later. Checking the object alone is
    // too early; wait until one of our methods actually exists.
    return typeof window.pywebview?.api?.get_state === 'function';
  }

  function startDesktop() {
    if (booted || !apiReady()) return;
    booted = true;
    api = window.pywebview.api;
    startApp();
  }

  function startWeb() {
    if (booted) return;
    booted = true;
    webMode = true;
    document.body.classList.add('is-web');
    startApp();
  }

  function boot() {
    if (document.querySelector('meta[name="multi-tagger-web"]')) {
      startWeb();
      return;
    }
    if (apiReady()) {
      startDesktop();
      return;
    }
    // pywebviewready fires after pywebview has populated window.pywebview.api.
    window.addEventListener('pywebviewready', startDesktop, {once: true});
    // The server marks its own pages with the meta tag above. Everything else
    // is the desktop shell, which can take a moment to inject its API.
    let attempts = 0;
    const timer = setInterval(() => {
      if (booted) { clearInterval(timer); return; }
      if (apiReady()) {
        clearInterval(timer);
        startDesktop();
        return;
      }
      attempts += 1;
      if (attempts === 100 && !window.pywebview && location.protocol === 'file:') {
        toast('Open MultiTagger from the app, or use its local server address.', true);
      }
    }, 100);
  }

  async function startApp() {
    if (started) return;
    started = true;
    try {
      state = await call('get_state');
      progressSince = Number(state.event_id) || 0;
      loadClothesSelection();
      capturePanelDefaults();
      fillModels();
      initPanels();
      applyPreferences();
      renderTabs();
      applyPanelLayout();
      try { applyFont(await call('get_font')); } catch { applyFont(null); }
      await loadWallpaper();
      bind();
      showResult('tag', null);
      showResult('pixai', null);
      showCaption(null);
      showGround(null);
      showClothes(null);
      showUpscale(null);
      renderUpscaleQueue();
      renderMetaGallery();
      selectImage(null);
      changePage(startupTab(), true);
      scheduleGrow();
      if (webMode) startProgressPolling();
      updatePcInfo(state.gpu);
      startTipRotation();
      startGpuPolling();
      updateServerInfo(state.server || {});
    } catch (error) {
      toast(error.message, true);
    }
  }

  window.multiTagger = {
    onProgress,
    toast,
    showPage: changePage,
    absorb,
    resetPanelLayout,
    get layoutDefaults() { return layoutDefaults; },
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot, {once: true});
  else boot();
})();
