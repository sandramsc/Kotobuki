/* Local opt-in soundtrack; independent of the galaxy animation. */
(() => {
  'use strict';
  const controls = document.getElementById('orbitControls');
  const motion = document.getElementById('motionBtn');
  if (!controls || !motion || document.getElementById('musicBtn')) return;
  const sound = new Audio();
  sound.preload = 'none';
  sound.loop = true;
  sound.volume = 0.25;

  const button = document.createElement('button');
  button.id = 'musicBtn';
  button.type = 'button';
  controls.insertBefore(button, motion);
  function paint() {
    const playing = !sound.paused && !sound.ended;
    button.textContent = playing ? '♫' : '♪';
    button.title = (playing ? 'Pause' : 'Play') + ' Midnight Bounce — AI-generated for The Sky We Share';
    button.setAttribute('aria-label', button.title);
    button.setAttribute('aria-pressed', String(playing));
    button.style.color = playing ? '#f0d7a4' : '';
  }
  function reportFailure() {
    const message = 'Music could not play. Please try again.';
    if (typeof window.notify === 'function') window.notify(message);
    else button.title = message;
  }
  let waiting = false;
  button.addEventListener('click', async () => {
    if (waiting) return;
    if (!sound.paused) { sound.pause(); paint(); return; }
    waiting = true;
    try {
      if (!sound.getAttribute('src')) sound.src = '/sky-lofi.mp3?v=bounce1';
      await sound.play();
      if (typeof window.notify === 'function') window.notify('Midnight Bounce · AI-generated for Black Python Devs');
    } catch (error) {
      sound.pause();
      paint();
      reportFailure();
    } finally { waiting = false; paint(); }
  });
  for (const event of ['play', 'playing', 'pause', 'ended']) {
    sound.addEventListener(event, paint);
  }
  sound.addEventListener('error', () => { paint(); reportFailure(); });
  window.addEventListener('pagehide', () => sound.pause());
  paint();
})();
