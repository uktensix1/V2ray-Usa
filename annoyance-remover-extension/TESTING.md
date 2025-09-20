# Testing Instructions for Annoyance Remover

This guide explains how to load and test the Annoyance Remover extension in Firefox.

## 1. Loading the Extension

1.  Open Firefox and navigate to the `about:debugging` page.
2.  In the left-hand menu, click on **"This Firefox"**.
3.  Click the **"Load Temporary Add-on..."** button.
4.  Navigate to the `annoyance-remover-extension` directory and select the `manifest.json` file.
5.  The extension should now appear in the "Temporary Extensions" list, and its icon will be visible in the Firefox toolbar.

## 2. Testing Core Functionality

1.  **Test Hiding:** Navigate to a website known for having a cookie consent banner (e.g., `cnn.com`, `nytimes.com`, or any major news/e-commerce site).
    *   **Expected Result:** The cookie banner or any other pop-up overlay should be hidden shortly after the page loads. You might see it for a split second before it disappears.

2.  **Test Whitelisting:**
    *   With the extension enabled, go to a site where the banner was hidden.
    *   Click the extension's icon in the toolbar.
    *   Click the **"Whitelist this site"** button.
    *   **Expected Result:** The page will reload, and the cookie banner should now be **visible**. The extension is now inactive on this domain.

3.  **Test Toggling:**
    *   Go to a site with a banner (make sure it's not whitelisted). The banner should be hidden.
    *   Click the extension's icon and click **"Disable Extension"**.
    *   **Expected Result:** The page will reload, and the banner should be **visible**.
    *   Click the icon again and click **"Enable Extension"**.
    *   **Expected Result:** The page will reload, and the banner should be **hidden** again.

## 3. Testing the Options Page

1.  First, make sure you have at least one site whitelisted.
2.  Right-click the extension's icon in the toolbar and select **"Manage Extension"**.
3.  On the extension management page, click the three-dots menu (`...`) and select **"Options"**.
4.  A new tab will open with the options page.
    *   **Expected Result:** You should see a list of all the sites you have whitelisted.
5.  Find a site in the list and click the **"Remove"** button next to it.
    *   **Expected Result:** The site is immediately removed from the list.
6.  Navigate back to the site you just removed from the whitelist.
    *   **Expected Result:** The page should now have its annoyances hidden again, as it is no longer whitelisted.

## 4. How to Debug

*   **Content Script:** Logs and errors from `content.js` will appear in the normal Web Console of the web page you are on (press `Ctrl+Shift+K` or `F12` to open it).
*   **Background Script, Popup, and Options Page:** To see logs from `background.js`, `popup.js`, or `options.js`:
    1.  Go to `about:debugging`.
    2.  Find the "Annoyance Remover" extension in the list.
    3.  Click the **"Inspect"** button. This will open a dedicated developer tools window for the extension's background processes.

This concludes the testing instructions. The extension should now be fully functional.
