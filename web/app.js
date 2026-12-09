// Odoo Orbit
// El inicio de sesión y las cuentas se validan en el servidor (server.py) contra MySQL.
// Ventas, clientes e inventario usan datos ficticios.

// Datos y estado de la aplicación
const roles = ['Administrador', 'Gerente', 'Ventas', 'Inventario'];

let role = '', permittedViews = [], screen = 'Inicio', stale = false, noData = false, current = null, syncMode = 'Manual', syncResult = 'Correcto', syncMsg = '', autoTimer = null, updated = '29/11/2026 17:40', sortDir = 1, sortCol = 0, filtered = [], applied = {}, users = [];

// El servidor entrega estos datos después de iniciar sesión, según el rol
let sales = [], stock = [], customers = [];

const app = document.querySelector('#app'), modal = document.querySelector('#modal');

// Datos disponibles según la última sincronización
const getSales = () => noData ? [] : sales;

const getStock = () => noData ? [] : stock;

const getCustomers = () => noData ? [] : customers;

const isLow = x => x[3] !== null && x[2] < x[3];

const stockStatus = x => x[3] === null ? 'Sin mínimo: no se puede evaluar' : isLow(x) ? 'Stock bajo' : 'Normal';

// Texto sin acentos ni mayúsculas, para comparar búsquedas
const plain = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

const emptyText = () => noData ? 'No hay datos disponibles.' : 'No hay resultados.';

const money = n => n.toLocaleString('es-MX', { style: 'currency', currency: 'MXN' });

const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const opts = a => a.map(x => `<option>${esc(x)}</option>`).join('');


// Acceso: el servidor valida las credenciales y devuelve el rol y las vistas
function login(message = '') {
    role = '';
    permittedViews = [];
    current = null;
    sales = [];
    stock = [];
    customers = [];
    app.innerHTML = `<div class="login"><div class="logo">◉ Odoo Orbit</div><p class="muted">Dashboard ejecutivo · versión 1.0.0</p><h1>Iniciar sesión</h1><p>Ingresa tu cuenta registrada en Odoo Orbit.</p><form onsubmit="event.preventDefault();signIn()"><label>Usuario<input id="u" autocomplete="username" required></label><label>Contraseña<input id="p" type="password" autocomplete="current-password" required></label><button class="primary" style="width:100%">Iniciar sesión</button><button type="button" style="width:100%;margin-top:8px" onclick="cancelLogin()">Cancelar</button><p id="notice">${esc(message)}</p></form><small>Ventas, clientes e inventario son datos de demostración.</small></div>`;
}

function cancelLogin() {
    u.value = p.value = '';
    notice.textContent = 'Acceso cancelado.';
}

async function signIn() {
    notice.textContent = '';
    try {
        const response = await fetch('/api/login', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ usuario: document.querySelector('#u').value.trim(), password: document.querySelector('#p').value })
        });
        const data = await response.json();
        if (!response.ok) {
            notice.textContent = data.error;
            return;
        }
        await openSession(data);
    }
    catch (e) {
        notice.textContent = 'No hay conexión con el servidor.';
    }
}

// Pide los datos del rol y abre la primera vista autorizada por el servidor
async function openSession(data) {
    const response = await fetch('/api/datos');
    if (!response.ok)
        return login('No se pudieron consultar los datos.');
    ({ ventas: sales, inventario: stock, clientes: customers } = await response.json());
    role = data.rol;
    current = data.usuario;
    permittedViews = data.vistas;
    go(permittedViews[0]);
}

async function signOut() {
    try {
        await fetch('/api/logout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        login();
    }
    catch (e) {
        login('No hay conexión con el servidor.');
    }
}

// Si la sesión terminó o venció, se regresa al acceso
async function checkSession() {
    const response = await fetch('/api/session').catch(() => null);
    if (role && response && response.status === 401) {
        modal.close();
        login('Tu sesión terminó. Inicia sesión nuevamente.');
    }
}

// Al recargar la página se recupera la sesión, si sigue vigente
async function start() {
    try {
        const response = await fetch('/api/session');
        if (response.ok)
            return await openSession(await response.json());
    }
    catch (e) { }
    login();
}


// Permisos y navegación por rol
function allowed() {
    return permittedViews;
}

function statusHtml() {
    const text = noData ? 'Sin datos disponibles' : stale ? 'Sincronización pendiente · datos anteriores' : 'Última sincronización exitosa';
    return `Estado de datos: <span class="${stale ? 'warn' : 'ok'}">${text}</span>${noData ? '' : ' · ' + updated}${syncMode === 'Automática' ? ' · Actualización automática activa' : ''}`;
}

function go(s) {
    if (!allowed().includes(s))
        return;
    screen = s;
    sortCol = 0;
    sortDir = 1;
    app.innerHTML = `<aside><div class="logo">◉ Odoo Orbit</div><p style="color:#b9c1dd">ESPACIO DE TRABAJO</p>${allowed().map(x => `<button class="${x === s ? 'active' : ''}" onclick="go('${x}')">${x}</button>`).join('')}<hr style="border:0;border-top:1px solid #ffffff30"><button onclick="signOut()">Cerrar sesión</button><small style="color:#bbc4e0">Datos ficticios · Solo lectura Odoo</small></aside><main><header><div><h1>${s === 'Inicio' ? 'Panel ejecutivo' : s}</h1><small>Odoo Orbit / ${s}</small></div><div><span class="badge">${role}</span> <small>Acceso local · datos simulados</small></div></header><div class="panel" id="status" style="padding:12px">${statusHtml()}</div><div id="content"></div></main>`;
    render();
    checkSession();
}


// Indicadores y filtros
function metrics() {
    const card = (title, value, note) => `<div class="metric">${title}<strong>${noData ? '—' : value}</strong>${noData ? '<small>No se puede calcular el indicador: no hay datos disponibles.</small>' : note}</div>`;
    const total = money(getSales().reduce((s, x) => s + x[4], 0));
    return `<div class="grid">${role !== 'Inventario' ? card('Ventas totales', total, '<small>MXN · noviembre 2026</small>') + card('Clientes', getCustomers().length, '<small>Clientes registrados</small>') : ''}${role !== 'Ventas' ? card('Existencias bajas', getStock().filter(isLow).length, `<button onclick="go('Inventario')">Ver alertas</button>`) : ''}</div>`;
}

function filters(inventory = false) {
    return `<div class="panel filters">${inventory ? '' : `<label>Desde<input id="from" type="date" value="2026-11-01"></label><label>Hasta<input id="to" type="date" value="2026-11-30"></label>`}<label>Producto<select id="prod">${opts(['Todos', ...new Set(inventory ? stock.map(x => x[0]) : sales.map(x => x[1]))])}</select></label>${inventory ? '' : `<label>Cliente<select id="client">${opts(['Todos', ...customers])}</select></label>`}<label>Categoría<select id="cat">${opts(['Todas', 'Alimentos', 'Accesorios'])}</select></label><button class="primary" onclick="apply()">Aplicar filtros</button><button onclick="go(screen)">Limpiar</button></div><div id="notice"></div><div id="results"></div>`;
}


// Renderizado de pantallas
function render() {
    const c = document.querySelector('#content');
    if (screen === 'Inicio') {
        c.innerHTML = metrics() + `<div class="panel"><h2>Resumen de operaciones</h2><p>Consulta la información autorizada de ventas, clientes e inventario.</p>${allowed().filter(x => ['Ventas', 'Clientes', 'Inventario'].includes(x)).map(x => `<button onclick="go('${x}')">Consultar ${x}</button> `).join('')}</div>`;
        if (role !== 'Inventario')
            c.innerHTML += charts(getSales());
    }
    else if (['Ventas', 'Reportes', 'Inventario'].includes(screen)) {
        c.innerHTML = filters(screen === 'Inventario');
        apply();
    }
    else if (screen === 'Clientes') {
        c.innerHTML = `<div class="panel"><h2>Clientes registrados</h2><input id="search" placeholder="Buscar cliente" oninput="clientTable()"><div id="rows"></div></div>`;
        clientTable();
    }
    else if (screen === 'Usuarios')
        userPage();
    else {
        c.innerHTML = `<div class="panel"><h2>Conexión a Odoo</h2><p>Integración de solo lectura · Ventas, clientes e inventario</p><label>Modo de actualización<select id="mode" onchange="setMode(this.value)">${opts(['Manual', 'Automática'])}</select></label><br><label>Resultado de la prueba<select id="outcome" onchange="syncResult = this.value">${opts(['Correcto', 'Fallo con datos anteriores', 'Fallo sin datos previos'])}</select></label><p><button class="primary" onclick="sync()">Actualizar datos</button></p><p id="syncmsg"></p><small>En modo automático, la demostración actualiza los datos cada 15 segundos.</small></div>`;
        mode.value = syncMode;
        outcome.value = syncResult;
        syncmsg.textContent = syncMsg || 'Última actualización: ' + updated;
    }
}


// Simulación de sincronización con Odoo
function sync() {
    const before = noData;
    stale = syncResult !== 'Correcto';
    noData = syncResult === 'Fallo sin datos previos';
    if (!stale)
        updated = new Date().toLocaleString('es-MX', { dateStyle: 'short', timeStyle: 'medium' });
    syncMsg = noData ? 'Fallo de conexión. No hay datos disponibles.' : stale ? 'Fallo de conexión. Se conservan los últimos datos válidos.' : 'Sincronización simulada completada.';
    refreshStatus();
    if (role && screen !== 'Sincronización' && before !== noData)
        go(screen);
}

function setMode(value) {
    syncMode = value;
    clearInterval(autoTimer);
    if (syncMode === 'Automática')
        autoTimer = setInterval(sync, 15000);
    refreshStatus();
}

function refreshStatus() {
    if (!role)
        return;
    document.querySelector('#status').innerHTML = statusHtml();
    if (screen === 'Sincronización')
        syncmsg.textContent = syncMsg || 'Última actualización: ' + updated;
}


// Gráficas de ventas
function charts(a) {
    a = [...a].sort((x, y) => x[0].localeCompare(y[0]));
    const colors = ['#6654b8', '#42a6ab', '#e6ac56'];
    const by = i => Object.entries(a.reduce((o, x) => (o[x[i]] = (o[x[i]] || 0) + x[4], o), {}));
    const byProduct = by(1), byClient = by(3);
    const maxProduct = Math.max(1, ...byProduct.map(x => x[1])), maxSale = Math.max(1, ...a.map(x => x[4]));
    const total = byClient.reduce((s, x) => s + x[1], 0);
    const short = n => '$' + n.toLocaleString('es-MX');

    // Barras: ventas por producto
    const bars = byProduct.map(x => `<div class="bar" style="height:${x[1] / maxProduct * 80}%"><b>${short(x[1])}</b><span>${x[0]}</span></div>`).join('');

    // Líneas: ventas por periodo (con un solo registro se muestra el punto)
    const pts = a.map((x, i) => [a.length === 1 ? 150 : 18 + i * 266 / (a.length - 1), 135 - x[4] / maxSale * 110]);
    const dots = pts.map((x, i) => `<circle cx="${x[0]}" cy="${x[1]}" r="4.5" fill="#6353b7"><title>${a[i][0]}: ${money(a[i][4])}</title></circle>`).join('');
    const period = !a.length ? 'Sin datos' : a.length === 1 ? a[0][0] : a[0][0] + ' — ' + a.at(-1)[0];

    // Pastel: ventas por cliente
    let pos = 0;
    const stops = byClient.map((x, i) => {
        const start = pos;
        pos += x[1] / total * 100;
        return `${colors[i]} ${start}% ${pos}%`;
    });
    const legend = byClient.map((x, i) => `<small><span style="color:${colors[i]}">●</span> ${x[0]} ${money(x[1])}</small><br>`).join('');

    return `<div class="charts"><div class="chart"><h2>Ventas por producto</h2><div class="bars">${bars || '<small>Sin datos</small>'}</div></div><div class="chart"><h2>Ventas por periodo</h2><svg viewBox="0 0 300 155" width="100%"><path d="M10 10V140H295" stroke="#cbd4e3" fill="none"/><polyline points="${pts.map(x => x.join(',')).join(' ')}" fill="none" stroke="#6353b7" stroke-width="3"/>${dots}</svg><small>${period}</small></div><div class="chart"><h2>Ventas por cliente</h2><div class="pie" style="background:${total ? 'conic-gradient(' + stops.join(',') + ')' : '#eee'}"></div>${legend || '<small>Sin datos</small>'}</div></div>`;
}


// Filtrado, búsqueda y ordenamiento
function apply() {
    let inv = screen === 'Inventario';
    if (!inv && (!from.value || !to.value || from.value > to.value)) {
        notice.textContent = 'Corrige el rango de fechas.';
        filtered = [];
        results.innerHTML = '';
        return;
    }
    notice.textContent = '';
    applied = inv ? {} : { from: from.value, to: to.value, prod: prod.value, client: client.value, cat: cat.value };
    filtered = (inv ? getStock() : getSales()).filter(x => (prod.value === 'Todos' || x[inv ? 0 : 1] === prod.value) && (cat.value === 'Todas' || x[inv ? 1 : 2] === cat.value) && (inv || (x[0] >= from.value && x[0] <= to.value && (client.value === 'Todos' || x[3] === client.value))));
    results.innerHTML = (inv ? '' : charts(filtered)) + `<div class="panel"><h2>${inv ? 'Existencias y alertas' : 'Detalle de ventas'}</h2><div class="filters"><input id="search" placeholder="Buscar registros" oninput="drawTable()">${screen === 'Reportes' ? '<button class="primary" onclick="exportDialog()">Exportar reporte</button>' : ''}</div><div id="rows"></div></div>`;
    drawTable();
}

function visibleRows() {
    const inv = screen === 'Inventario';
    const key = x => inv && sortCol === 4 ? stockStatus(x) : x[sortCol] ?? -1;
    return filtered.filter(x => plain(x.join(' ')).includes(plain(search.value))).sort((a, b) => (typeof key(a) === 'number' ? key(a) - key(b) : key(a).localeCompare(key(b))) * sortDir);
}

function drawTable() {
    const inv = screen === 'Inventario', a = visibleRows();
    const heads = inv ? ['Producto', 'Categoría', 'Existencia', 'Mínimo', 'Estado'] : ['Fecha', 'Producto', 'Categoría', 'Cliente', 'Importe (MXN)'];
    const status = x => `<td><span class="${isLow(x) ? 'warn' : x[3] === null ? 'muted' : 'ok'}">${stockStatus(x)}</span></td>`;
    rows.innerHTML = `<table><thead><tr>${heads.map((x, i) => `<th onclick="sortCol=${i};sortDir*=-1;drawTable()">${x} ↕</th>`).join('')}</tr></thead><tbody>${a.map(x => '<tr>' + x.map((v, i) => `<td>${!inv && i === 4 ? money(v) : esc(v ?? '—')}</td>`).join('') + (inv ? status(x) : '') + '</tr>').join('')}</tbody></table>${a.length ? '' : `<p>${emptyText()}</p>`}${inv && a.length && !a.some(isLow) ? '<p>No existen alertas en la selección.</p>' : ''}`;
}


// Consulta de clientes
function clientTable() {
    const a = getCustomers().filter(x => plain(x).includes(plain(search.value))).sort((x, y) => x.localeCompare(y) * sortDir);
    rows.innerHTML = '<table><thead><tr><th onclick="sortDir*=-1;clientTable()">Cliente ↕</th><th>Estado</th></tr></thead><tbody>' + a.map(x => `<tr><td>${x}</td><td>Activo</td></tr>`).join('') + '</tbody></table>' + (a.length ? '' : `<p>${emptyText()}</p>`);
}


// Exportación de reportes con los datos de demostración
function exportDialog() {
    modal.innerHTML = `<h2>Exportar reporte</h2><p>Se conservarán los filtros y la búsqueda.</p><label>Formato<select id="format"><option value="PDF">PDF</option><option value="Excel">Excel (CSV)</option></select></label><p><button class="primary" onclick="exportReport()">Generar archivo</button> <button onclick="modal.close()">Cancelar</button></p><p id="expmsg"></p>`;
    modal.showModal();
}

function exportReport() {
    const a = visibleRows();
    if (!a.length) {
        expmsg.textContent = 'No hay datos para exportar. Ajusta los filtros e inténtalo de nuevo.';
        return;
    }
    try {
        if (format.value === 'PDF')
            download('Reporte_Odoo_Orbit.pdf', buildPdf(reportLines(a)), 'application/pdf');
        else
            download('Reporte_Odoo_Orbit.csv', '\uFEFF' + [['Fecha', 'Producto', 'Categoría', 'Cliente', 'Importe (MXN)'], ...a].map(x => x.join(',')).join('\r\n'), 'text/csv');
        expmsg.textContent = `Reporte ${format.value} generado: ${a.length} ${a.length === 1 ? 'registro' : 'registros'}. Revisa tus descargas.`;
    }
    catch (e) {
        expmsg.textContent = 'No se pudo generar el archivo. Inténtalo de nuevo.';
    }
}

function download(name, data, type) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([data], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Renglones del reporte en PDF
function reportLines(a) {
    const line = x => x[0].padEnd(13) + x[1].padEnd(12) + x[2].padEnd(14) + x[3].padEnd(18) + x[4].padStart(14);
    return [
        'ODOO ORBIT - REPORTE DE VENTAS', 'Datos ficticios de demostración', '',
        'Generado por: ' + role, 'Periodo: ' + applied.from + ' a ' + applied.to,
        'Producto: ' + applied.prod + '   Cliente: ' + applied.client + '   Categoría: ' + applied.cat, '',
        line(['Fecha', 'Producto', 'Categoría', 'Cliente', 'Importe MXN']), '-'.repeat(71),
        ...a.map(x => line([x[0], x[1], x[2], x[3], money(x[4])])), '-'.repeat(71),
        line(['Total', '', '', '', money(a.reduce((s, x) => s + x[4], 0))])
    ];
}

// PDF mínimo de una página, sin librerías externas
function buildPdf(lines) {
    const text = 'BT /F1 11 Tf 16 TL 50 730 Td ' + lines.map(x => '(' + x.replace(/[\\()]/g, '\\$&') + ') Tj T*').join(' ') + ' ET';
    const objects = [
        '<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        '<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>',
        `<< /Length ${text.length} >>\nstream\n${text}\nendstream`
    ];
    let pdf = '%PDF-1.4\n', offsets = [];
    objects.forEach((x, i) => {
        offsets.push(pdf.length);
        pdf += `${i + 1} 0 obj\n${x}\nendobj\n`;
    });
    const start = pdf.length;
    pdf += `xref\n0 6\n0000000000 65535 f \n${offsets.map(x => String(x).padStart(10, '0') + ' 00000 n \n').join('')}trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${start}\n%%EOF`;
    return Uint8Array.from(pdf, c => c.charCodeAt(0));
}


// Administración de usuarios: el servidor guarda los cambios en MySQL
async function callUsers(data) {
    const options = data && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) };
    const response = await fetch('/api/usuarios', options).catch(() => null);
    if (!response)
        throw new Error('No hay conexión con el servidor.');
    const result = await response.json();
    if (response.status === 401) {
        modal.close();
        login('Tu sesión terminó. Inicia sesión nuevamente.');
    }
    if (!response.ok)
        throw new Error(result.error);
    users = result.usuarios;
}

async function userPage(message = '') {
    let problem = '';
    if (!message) {
        users = [];
        await callUsers().catch(e => problem = e.message);
    }
    if (!role || screen !== 'Usuarios')
        return;
    content.innerHTML = `<div class="panel"><h2>Cuentas de Odoo Orbit</h2>${message ? `<p class="ok">${esc(message)}</p>` : ''}${problem ? `<p class="warn">${esc(problem)}</p>` : ''}<button class="primary" onclick="editUser(-1)">Registrar usuario</button><table><tr><th>Usuario</th><th>Nombre</th><th>Rol</th><th>Estado</th><th>Acciones</th></tr>${users.map((x, i) => `<tr><td>${esc(x.usuario)}</td><td>${esc(x.nombre)}</td><td>${esc(x.rol)}</td><td>${x.activo ? 'Activo' : 'Inactivo'}</td><td><button onclick="editUser(${i})">Editar</button> <button onclick="confirmActive(${i}, ${!x.activo})" ${x.usuario === current ? 'disabled title="No puedes dar de baja tu propia cuenta"' : ''}>${x.activo ? 'Dar de baja' : 'Reactivar'}</button></td></tr>`).join('')}</table></div>`;
}

function editUser(i) {
    const x = users[i] || { usuario: '', nombre: '', rol: 'Ventas' };
    modal.innerHTML = `<h2>${i < 0 ? 'Registrar' : 'Modificar'} usuario</h2><form onsubmit="event.preventDefault();saveUser(${i})"><label>Usuario<input id="eu" required value="${esc(x.usuario)}" ${i < 0 ? '' : 'readonly'}></label><label>Nombre<input id="en" required value="${esc(x.nombre)}"></label><label>Rol<select id="er">${opts(roles)}</select></label>${i < 0 ? '<label>Contraseña (mínimo 12 caracteres)<input id="ep" type="password" autocomplete="new-password" required></label>' : ''}<p><button class="primary">Guardar</button> <button type="button" onclick="modal.close()">Cancelar</button></p><p id="err"></p></form>`;
    er.value = x.rol;
    modal.showModal();
}

function saveUser(i) {
    const data = { accion: i < 0 ? 'crear' : 'actualizar', usuario: eu.value.trim(), nombre: en.value.trim(), rol: er.value };
    if (i < 0)
        data.password = ep.value;
    else
        data.activo = users[i].activo;
    return changeUser(data, `Usuario ${data.usuario} ${i < 0 ? 'registrado' : 'actualizado'} correctamente.`);
}

function confirmActive(i, active) {
    modal.innerHTML = `<h2>${active ? 'Reactivar' : 'Dar de baja'}</h2><p>${active ? `¿Reactivar a <b>${esc(users[i].usuario)}</b>? Podrá volver a iniciar sesión.` : `¿Confirmar la baja de <b>${esc(users[i].usuario)}</b>? La cuenta no podrá iniciar sesión.`}</p><p><button class="primary" onclick="setActive(${i}, ${active})">${active ? 'Confirmar' : 'Confirmar baja'}</button> <button onclick="modal.close()">Cancelar</button></p><p id="err"></p>`;
    modal.showModal();
}

function setActive(i, active) {
    const { usuario, nombre, rol } = users[i];
    return changeUser({ accion: 'actualizar', usuario, nombre, rol, activo: active }, `Usuario ${usuario} ${active ? 'reactivado' : 'dado de baja'} correctamente.`);
}

async function changeUser(data, message) {
    try {
        await callUsers(data);
        modal.close();
        userPage(message);
    }
    catch (e) {
        err.textContent = e.message;
    }
}

start();
