document.querySelectorAll('[data-move]').forEach(button => {
  button.addEventListener('click', () => {
    const row = button.closest('tr');
    const up = button.dataset.move === 'up';
    const other = up ? row.previousElementSibling : row.nextElementSibling;
    if (!other) return;
    if (up) other.before(row);
    else other.after(row);
    button.focus();
    row.scrollIntoView({block: 'nearest'});
  });
});
document.querySelectorAll('input[name^="entry_"]:enabled').forEach(entry => {
  const required = entry.closest('tr').querySelector('input[name^="required_"]');
  function sync() {
    required.disabled = !entry.checked;
    if (!entry.checked) required.checked = false;
  }
  entry.addEventListener('change', sync);
  sync();
});
const kind = document.querySelector('#id_kind');
if (kind) {
  const options = document.querySelector('#id_options').parentElement;
  const toggle = () => { options.hidden = kind.value !== 'choice'; };
  kind.addEventListener('change', toggle);
  toggle();
}
