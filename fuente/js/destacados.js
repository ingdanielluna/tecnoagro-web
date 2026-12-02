/*
  Arrows for the featured-products carousel on the home page (index.html, section #destacados).
  Why it exists: the list scrolls sideways by swipe or trackpad, but a computer with a plain mouse wheel needs
  buttons to move it. Approved by Daniel on 30 Nov 2026. It does nothing else: no tracking, no network requests.
  Without this script the arrows stay hidden and the list still scrolls by swipe, trackpad or scrollbar.
*/
const carousel = document.querySelector('.carrusel');
const productList = carousel?.querySelector('.destacados');
const previousButton = carousel?.querySelector('.carrusel-flecha--anterior');
const nextButton = carousel?.querySelector('.carrusel-flecha--siguiente');

/** Scrolls by the cards that are fully in view, so each click shows the next set; at least one card. */
function scrollByPage(direction) {
  const firstCard = productList.querySelector('li');
  const cardStep = firstCard.getBoundingClientRect().width + parseFloat(getComputedStyle(productList).columnGap);
  const fullCardsInView = Math.max(1, Math.floor((productList.clientWidth + 1) / cardStep));
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  productList.scrollBy({
    left: direction * fullCardsInView * cardStep,
    behavior: prefersReducedMotion ? 'auto' : 'smooth',
  });
}

/** Turns off the arrow at each end, and centres both arrows on the photo row (the photos are square). */
function updateArrows() {
  const lastScrollPosition = productList.scrollWidth - productList.clientWidth;
  const halfPhotoHeight = productList.querySelector('.destacado-foto').offsetHeight / 2;

  previousButton.disabled = productList.scrollLeft <= 1;
  nextButton.disabled = productList.scrollLeft >= lastScrollPosition - 1;
  carousel.style.setProperty('--mitad-foto', `${halfPhotoHeight}px`);
}

if (productList && previousButton && nextButton) {
  previousButton.hidden = false;
  nextButton.hidden = false;

  previousButton.addEventListener('click', () => scrollByPage(-1));
  nextButton.addEventListener('click', () => scrollByPage(1));
  productList.addEventListener('scroll', updateArrows, { passive: true });
  window.addEventListener('resize', updateArrows);

  updateArrows();
}
