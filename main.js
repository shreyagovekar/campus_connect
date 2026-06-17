// Campus Connect - Premium Client-Side Interactions

document.addEventListener('DOMContentLoaded', () => {
  // Apply fade-in animation to elements sequentially
  const animatedElements = document.querySelectorAll('.fade-in-up');
  animatedElements.forEach((el, index) => {
    el.style.animationDelay = `${index * 0.1}s`;
  });

  // Modal Functionality
  const modalOverlays = document.querySelectorAll('.modal-overlay');
  const modalCloseBtns = document.querySelectorAll('[data-close-modal]');
  const modalTriggers = document.querySelectorAll('[data-open-modal]');

  modalTriggers.forEach(trigger => {
    trigger.addEventListener('click', (e) => {
      e.preventDefault();
      const targetId = trigger.getAttribute('data-open-modal');
      const targetModal = document.getElementById(targetId);
      if (targetModal) {
        targetModal.classList.add('active');
        document.body.style.overflow = 'hidden';
      }
    });
  });

  modalCloseBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const activeModal = btn.closest('.modal-overlay');
      if (activeModal) {
        activeModal.classList.remove('active');
        document.body.style.overflow = '';
      }
    });
  });

  modalOverlays.forEach(overlay => {
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        overlay.classList.remove('active');
        document.body.style.overflow = '';
      }
    });
  });

  // Dynamic Search Filter for Table lists (e.g., student name search in Admin page)
  const searchInput = document.getElementById('tableSearch');
  const targetTable = document.querySelector('.custom-table');
  
  if (searchInput && targetTable) {
    searchInput.addEventListener('input', () => {
      const query = searchInput.value.toLowerCase().trim();
      const rows = targetTable.querySelectorAll('tbody tr');
      
      rows.forEach(row => {
        const textContent = row.textContent.toLowerCase();
        if (textContent.includes(query)) {
          row.style.display = '';
        } else {
          row.style.display = 'none';
        }
      });
    });
  }
});

// Helper function to prefill edit modals in Admin/Faculty portal
function openEditStudentModal(modalId, studentData) {
  const modal = document.getElementById(modalId);
  if (modal) {
    // Fill in values
    modal.querySelector('[name="email"]').value = studentData.email || '';
    modal.querySelector('[name="name"]').value = studentData.name || '';
    modal.querySelector('[name="roll_no"]').value = studentData.roll_no || '';
    modal.querySelector('[name="department"]').value = studentData.department || '';
    modal.querySelector('[name="semester"]').value = studentData.semester || '';
    modal.querySelector('[name="contact"]').value = studentData.contact || '';
    modal.querySelector('[name="address"]').value = studentData.address || '';
    
    // Set form to update action
    modal.querySelector('[name="action"]').value = 'update';
    
    // Enable/disable key field to avoid editing email
    const emailInput = modal.querySelector('[name="email"]');
    if (emailInput) {
      emailInput.readOnly = true;
      emailInput.style.opacity = '0.6';
    }
    
    // Open modal
    modal.classList.add('active');
  }
}

function openEditFacultyModal(modalId, facultyData) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.querySelector('[name="email"]').value = facultyData.email || '';
    modal.querySelector('[name="name"]').value = facultyData.name || '';
    modal.querySelector('[name="department"]').value = facultyData.department || '';
    modal.querySelector('[name="designation"]').value = facultyData.designation || '';
    modal.querySelector('[name="contact"]').value = facultyData.contact || '';
    modal.querySelector('[name="office_location"]').value = facultyData.office_location || '';
    
    modal.querySelector('[name="action"]').value = 'update';
    
    const emailInput = modal.querySelector('[name="email"]');
    if (emailInput) {
      emailInput.readOnly = true;
      emailInput.style.opacity = '0.6';
    }
    
    modal.classList.add('active');
  }
}
