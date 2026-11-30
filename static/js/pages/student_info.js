function toggleSidebar() {
      const sidebar = document.getElementById('sidebar');
      const studentListContainer = document.getElementById('studentListContainer');
      sidebar.classList.toggle('open');
      studentListContainer.classList.toggle('sidebar-open');
    }

    function searchFunction() {
      const input = document.getElementById('searchInput').value.toLowerCase();
      const rows = document.querySelectorAll("#studentTableBody tr");

      rows.forEach(row => {
        const rollno = row.querySelector(".rollno").textContent.toLowerCase();
        const name = row.querySelector(".name").textContent.toLowerCase();
        if (rollno.includes(input) || name.includes(input)) {
          row.style.display = "";
        } else {
          row.style.display = "none";
        }
      });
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
