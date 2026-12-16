// Paint the saved color before the first frame. Python preferences remain authoritative.
(() => {
  try {
    const theme = localStorage.getItem('multiTagger.theme');
    const color = localStorage.getItem('multiTagger.color');
    const custom = localStorage.getItem('multiTagger.customColor');
    const colors = [
      'violet-red', 'gold', 'brick-red', 'plum', 'orchid', 'mint-dark',
      'purple', 'indigo', 'crimson', 'blue', 'teal', 'pink', 'amber', 'slate',
      'emerald', 'cyan', 'coral', 'rose', 'coffee', 'graphite', 'custom',
    ];
    if (colors.includes(color)) document.documentElement.dataset.color = color;
    else document.documentElement.dataset.color = 'violet-red';
    if (color === 'custom' && custom && /^#[0-9a-f]{6}$/i.test(custom)) {
      document.documentElement.style.setProperty('--custom-accent', custom);
    }
    if (theme === 'light' || theme === 'dark') document.documentElement.dataset.theme = theme;
    else if (theme === 'system') {
      document.documentElement.dataset.theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
  } catch { /* A private WebView can deny local storage. */ }
})();
