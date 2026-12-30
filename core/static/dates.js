// Keep the named ISO field for Django, date constraints and recipe filtering.
for (const field of document.querySelectorAll('input[type="date"]')) {
    if (!field.showPicker || field.hidden || field.disabled || field.readOnly) continue;
    const wrap = document.createElement('span');
    wrap.className = 'date-display';
    const text = document.createElement('input');
    text.className = 'date-text';
    text.placeholder = 'gg.aa.yyyy';
    text.required = field.required;
    text.autocomplete = 'off';
    const label = field.labels[0]?.textContent.trim() || field.getAttribute('aria-label') || 'Tarih';
    text.setAttribute('aria-label', label + ' (gün.ay.yıl)');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'date-open';
    button.textContent = '▦';
    button.title = label + ' için takvimi aç';
    button.setAttribute('aria-label', button.title);
    field.before(wrap);
    wrap.append(text, field, button);
    field.classList.add('date-native');
    field.tabIndex = -1;
    field.required = false;
    for (const labelNode of Array.from(field.labels)) {        if (field.id && labelNode.htmlFor === field.id) {            text.id = field.id + '-display';            labelNode.htmlFor = text.id;        }    }
    button.onclick = () => field.showPicker();

    function refresh() {
        text.value = field.value.split('-').reverse().join('.');
        text.setCustomValidity(field.validationMessage);
    }
    let editing = false;
    text.addEventListener('input', () => {
        const value = text.value.trim();
        const iso = /^\d{2}\.\d{2}\.\d{4}$/.test(value) ? value.split('.').reverse().join('-') : '';
        field.value = iso;
        text.setCustomValidity(value && !field.value
            ? 'Geçerli bir tarih girin (gg.aa.yyyy).' : field.validationMessage);
        editing = true;
        field.dispatchEvent(new Event('input', {bubbles:true}));
        field.dispatchEvent(new Event('change', {bubbles:true}));
        editing = false;
    });
    for (const event of ['input', 'change']) {
        field.addEventListener(event, () => { if (!editing) refresh(); });
    }
    field.form?.addEventListener('reset', () => requestAnimationFrame(refresh));
    window.addEventListener('pageshow', refresh);
    refresh();
}
