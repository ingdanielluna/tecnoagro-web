/*
  Closes the phone and tablet menu (the <details class="menu-movil"> in the header) after a link in it is tapped.
  Why it exists: on the home page the menu links jump within the same page, so without this the menu would stay
  open over the content. Approved by Daniel on 29 Nov 2026. It does nothing else: no tracking, no network requests.
  Without this script the menu still opens, closes and navigates; it only stays open after a jump on the home page.
*/
const phoneMenu = document.querySelector('.menu-movil');

if (phoneMenu) {
  phoneMenu.addEventListener('click', (event) => {
    const tappedLink = event.target.closest('a');

    if (tappedLink) {
      phoneMenu.open = false;
    }
  });
}
