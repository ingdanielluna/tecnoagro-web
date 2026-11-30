/*
  Pause and play button for the looping video at the top of the home page (index.html).
  Why it exists: moving content that plays for more than 5 seconds needs a way to stop it
  (WCAG 2.2.2, Web Content Accessibility Guidelines). Approved by Daniel on 29 Nov 2026 as the
  site's only script. It does nothing else: no tracking, no network requests.
  Without this script the button stays hidden and the video still plays; visitors who ask their
  device for reduced motion never get the video (see the <source> media rules and site.css).
*/
const heroVideo = document.querySelector('.portada-inicio-video');
const pauseButton = document.querySelector('.video-pausa');

if (heroVideo && pauseButton) {
  pauseButton.hidden = false;

  pauseButton.addEventListener('click', () => {
    const isPausing = !heroVideo.paused;

    if (isPausing) {
      heroVideo.pause();
    } else {
      heroVideo.play();
    }

    pauseButton.setAttribute('aria-pressed', String(isPausing));
    pauseButton.setAttribute('aria-label', isPausing ? 'Reproducir el video' : 'Pausar el video');
  });
}
