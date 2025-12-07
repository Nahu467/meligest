async function loadSellers(){
  const r = await fetch('/api/sellers');
  const data = await r.json();
  const sel = document.getElementById('sellerSelect');
  sel.innerHTML = '';
  data.forEach(s => {
    const opt = document.createElement('option');
    opt.value = s.id;
    opt.textContent = s.nickname || s.id;
    sel.appendChild(opt);
  });
}
async function loadItems(){
  const sellerId = document.getElementById('sellerSelect').value;
  const q = document.getElementById('searchText').value;
  const r = await fetch(`/api/sellers/${sellerId}/items?q=${encodeURIComponent(q)}`);
  const data = await r.json();
  const tbody = document.querySelector('#itemsTable tbody');
  tbody.innerHTML = '';
  data.items.forEach(it => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${it.id}</td><td>${it.title}</td><td>${it.price}</td><td>${it.available_quantity}</td><td>${it.status}</td>
    <td><button onclick="editPrice(${it.id})">Precio</button></td>`;
    tbody.appendChild(tr);
  });
}
function editPrice(id){
  const price = prompt('Nuevo precio:');
  if(!price) return;
  fetch(`/api/items/${id}`, {
    method:'PUT',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({price:parseFloat(price)})
  }).then(r=>r.json()).then(j=>{
    alert(JSON.stringify(j));
    loadItems();
  });
}
window.addEventListener('load', ()=>{ loadSellers(); });
