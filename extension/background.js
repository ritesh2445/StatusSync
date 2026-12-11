chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'statusExpiringSoon') {
    chrome.notifications.create({
      type: 'basic',
      iconUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      title: 'StatusSync — Status Expiring Soon',
      message: 'Your active status is about to expire and revert to Available.',
      priority: 2,
    });
  }
});
