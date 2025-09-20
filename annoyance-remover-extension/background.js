// Initialize default settings on installation
browser.runtime.onInstalled.addListener(() => {
  browser.storage.local.get(['isEnabled', 'whitelist'], (result) => {
    if (result.isEnabled === undefined) {
      browser.storage.local.set({ isEnabled: true });
    }
    if (result.whitelist === undefined) {
      browser.storage.local.set({ whitelist: [] });
    }
  });
});

// Listen for messages from other scripts
browser.runtime.onMessage.addListener((request, sender, sendResponse) => {
  (async () => {
    if (request.action === 'get-status') {
      const { isEnabled, whitelist } = await browser.storage.local.get(['isEnabled', 'whitelist']);
      const tab = await getCurrentTab();
      const hostname = new URL(tab.url).hostname;
      const isWhitelisted = (whitelist || []).includes(hostname);
      sendResponse({ isEnabled: isEnabled, isWhitelisted: isWhitelisted });
    }
    else if (request.action === 'toggle-enabled') {
      const { isEnabled } = await browser.storage.local.get('isEnabled');
      await browser.storage.local.set({ isEnabled: !isEnabled });
      sendResponse({ newState: !isEnabled });
      reloadCurrentTab();
    }
    else if (request.action === 'add-whitelist') {
      const tab = await getCurrentTab();
      if (tab.url) {
        const hostname = new URL(tab.url).hostname;
        const { whitelist } = await browser.storage.local.get('whitelist');
        if (!whitelist.includes(hostname)) {
          whitelist.push(hostname);
          await browser.storage.local.set({ whitelist: whitelist });
          sendResponse({ success: true, hostname: hostname });
          reloadCurrentTab();
        } else {
          sendResponse({ success: false, message: 'Hostname already whitelisted.' });
        }
      } else {
         sendResponse({ success: false, message: 'Cannot get URL of current tab.' });
      }
    }
    else if (request.action === 'get-whitelist') {
        const { whitelist } = await browser.storage.local.get('whitelist');
        sendResponse({ whitelist: whitelist || [] });
    }
    else if (request.action === 'remove-whitelist') {
        const { hostname } = request;
        let { whitelist } = await browser.storage.local.get('whitelist');
        whitelist = whitelist.filter(h => h !== hostname);
        await browser.storage.local.set({ whitelist: whitelist });
        sendResponse({ success: true });
    }
  })();
  // Return true to indicate that the response is sent asynchronously
  return true;
});

// Helper function to get the current active tab
async function getCurrentTab() {
    let [tab] = await browser.tabs.query({ active: true, currentWindow: true });
    return tab;
}

// Helper function to reload the current tab
async function reloadCurrentTab() {
    const tab = await getCurrentTab();
    if(tab && tab.id) {
        browser.tabs.reload(tab.id);
    }
}

// Before the content script runs, it will ask for status.
// We need to modify content.js to do this check.
// This background script is now ready to answer.
