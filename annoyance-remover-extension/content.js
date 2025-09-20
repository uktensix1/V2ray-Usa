// First, check if the script should run on this page
browser.runtime.sendMessage({ action: 'get-status' }, (response) => {
  if (response && response.isEnabled && !response.isWhitelisted) {
    // If enabled and not whitelisted, run the script
    main();
  }
});

function main() {
  // List of selectors for typical annoyance elements
  const selectors = [
    // Cookie Banners
    '[id*="cookie"]',
  '[class*="cookie"]',
  '[id*="consent"]',
  '[class*="consent"]',
  '[id*="banner"]',
  '[class*="banner"]',

  // Overlays & Popups
  '[id*="overlay"]',
  '[class*="overlay"]',
  '[id*="popup"]',
  '[class*="popup"]',
  '[id*="modal"]',
  '[class*="modal"]',

  // Subscription boxes
  '[id*="subscribe"]',
  '[class*="subscribe"]',

  // Adblock messages
  '[id*="adblock"]',
  '[class*="adblock"]'
];

// Keywords to check in element's text content
const keywords = [
  'cookie', 'consent', 'accept', 'privacy', 'adblock', 'subscribe'
];

// Function to hide an element safely
function hideElement(element) {
  // Safety check: Don't hide the body or html element
  if (element === document.body || element === document.documentElement) {
    return;
  }

  const originalDisplay = element.style.display;
  const bodyScrollHeightBefore = document.body.scrollHeight;

  element.style.display = 'none !important';

  // Check if hiding the element broke the layout
  const bodyScrollHeightAfter = document.body.scrollHeight;
  if (bodyScrollHeightAfter < bodyScrollHeightBefore / 2 && bodyScrollHeightAfter < 500) {
    // It seems we broke the layout, revert the change
    element.style.display = originalDisplay;
    console.log('Annoyance Remover: Reverted hiding an element to prevent layout breakage.', element);
    return;
  }

  console.log('Annoyance Remover: Hid element', element);
}

// Function to scan the DOM for annoying elements
function scanAndHide() {
  // Combine selectors into a single query
  const query = selectors.join(', ');
  document.querySelectorAll(query).forEach(hideElement);

  // Also check elements containing keywords
  const allElements = document.getElementsByTagName('*');
  for (let i = 0; i < allElements.length; i++) {
    const element = allElements[i];
    const elementText = (element.textContent || "").toLowerCase();
    if (keywords.some(keyword => elementText.includes(keyword))) {
        // More targeted check to avoid hiding main content
        const classAndId = (element.className + element.id).toLowerCase();
        if(keywords.some(keyword => classAndId.includes(keyword))) {
            hideElement(element);
        }
    }
  }
}

// Use a MutationObserver to watch for dynamically added elements
const observer = new MutationObserver((mutations) => {
  mutations.forEach((mutation) => {
    mutation.addedNodes.forEach((node) => {
      if (node.nodeType === 1) { // ELEMENT_NODE
        // Check if the new node itself is an annoyance
        if (selectors.some(selector => node.matches(selector))) {
          hideElement(node);
        }
        // Check if any children of the new node are annoyances
        const query = selectors.join(', ');
        node.querySelectorAll(query).forEach(hideElement);
      }
    });
  });
});

// Start observing the entire document
observer.observe(document.documentElement, {
  childList: true,
  subtree: true
});

// Initial scan on script load
  scanAndHide();
}
