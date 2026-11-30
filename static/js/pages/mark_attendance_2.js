function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const card = document.querySelector('.card');

    sidebar.classList.toggle('open');
    card.classList.toggle('sidebar-open');
  }
  function searchFunction() {
              const input = document.getElementById('searchInput');
              const filter = input.value.toLowerCase();
              const ul = document.getElementById('sidebarLinks');
              const li = ul.getElementsByTagName('li');
        
              for (let i = 0; i < li.length; i++) {
                const a = li[i].getElementsByTagName('a')[0];
                if (a.innerHTML.toLowerCase().indexOf(filter) > -1) {
                  li[i].style.display = '';
                } else {
                  li[i].style.display = 'none';
                }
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
