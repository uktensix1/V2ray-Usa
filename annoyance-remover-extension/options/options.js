document.addEventListener('DOMContentLoaded', () => {
  const whitelistList = document.getElementById('whitelist-list');

  // Function to render the whitelist
  function renderWhitelist(whitelist) {
    // Clear the current list
    whitelistList.innerHTML = '';

    if (!whitelist || whitelist.length === 0) {
      const li = document.createElement('li');
      li.textContent = 'No sites are whitelisted.';
      whitelistList.appendChild(li);
      return;
    }

    // Add each whitelisted site to the list
    whitelist.forEach((hostname) => {
      const li = document.createElement('li');
      const text = document.createElement('span');
      text.textContent = hostname;

      const removeButton = document.createElement('button');
      removeButton.textContent = 'Remove';
      removeButton.addEventListener('click', () => {
        // Send message to background to remove the site
        browser.runtime.sendMessage({ action: 'remove-whitelist', hostname: hostname }, () => {
          // Refresh the list after removing
          loadWhitelist();
        });
      });

      li.appendChild(text);
      li.appendChild(removeButton);
      whitelistList.appendChild(li);
    });
  }

  // Function to load the whitelist from storage
  function loadWhitelist() {
    browser.runtime.sendMessage({ action: 'get-whitelist' }, (response) => {
      if (response && response.whitelist) {
        renderWhitelist(response.whitelist);
      }
    });
  }

  // Initial load of the whitelist
  loadWhitelist();
});
