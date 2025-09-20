document.addEventListener('DOMContentLoaded', () => {
  const toggleButton = document.getElementById('toggle-enabled');
  const whitelistButton = document.getElementById('add-whitelist');

  // Get initial status and update the UI
  browser.runtime.sendMessage({ action: 'get-status' }, (response) => {
    if (response) {
      updateToggleButton(response.isEnabled);
      if (response.isWhitelisted) {
        whitelistButton.textContent = 'Site is Whitelisted';
        whitelistButton.disabled = true;
      }
    }
  });

  // Add click listener for the toggle button
  toggleButton.addEventListener('click', () => {
    browser.runtime.sendMessage({ action: 'toggle-enabled' }, (response) => {
      if (response) {
        updateToggleButton(response.newState);
        window.close(); // Close the popup
      }
    });
  });

  // Add click listener for the whitelist button
  whitelistButton.addEventListener('click', () => {
    browser.runtime.sendMessage({ action: 'add-whitelist' }, (response) => {
      if (response && response.success) {
        whitelistButton.textContent = 'Site Whitelisted';
        whitelistButton.disabled = true;
        window.close(); // Close the popup
      } else if (response && response.message) {
        // Handle cases where the site is already whitelisted or URL is invalid
        console.error(response.message);
      }
    });
  });

  // Helper function to update the toggle button's text
  function updateToggleButton(isEnabled) {
    toggleButton.textContent = isEnabled ? 'Disable Extension' : 'Enable Extension';
  }
});
