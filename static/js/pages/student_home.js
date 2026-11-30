// Function to toggle sidebar
    
  function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const contentContainer = document.querySelector('.content-container');
    const isOpen = sidebar.classList.contains('open');

    if (isOpen) {
      sidebar.classList.remove('open');
      contentContainer.classList.remove('sidebar-open');
    } else {
      sidebar.classList.add('open');
      contentContainer.classList.add('sidebar-open');
    }
  }
    // script.js
document.addEventListener('DOMContentLoaded', function() {
  var dropdownIcon = document.getElementById('dropdown-icon');
  var userMenu = document.getElementById('user-menu');

  dropdownIcon.addEventListener('click', function() {
    userMenu.classList.toggle('hidden');
  });

  // Close dropdown if clicked outside
  document.addEventListener('click', function(event) {
    if (!dropdownIcon.contains(event.target) && !userMenu.contains(event.target)) {
      userMenu.classList.add('hidden');
    }
  });
});
