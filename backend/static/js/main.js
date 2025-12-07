console.log("Meli Gestor UI cargada");

const forceSyncBtn = document.getElementById("btnForceSync");
if (forceSyncBtn) {
  forceSyncBtn.addEventListener("click", async () => {
    if (!confirm("¿Forzar sincronización inicial? Esto puede tardar si tenés muchas publicaciones.")) return;
    try {
      const res = await fetch("/api/force_sync", { method: "POST" });
      const data = await res.json();
      alert("Sync completa. Items importados: " + (data.items_imported ?? "?"));
      location.reload();
    } catch (e) {
      alert("Error llamando a /api/force_sync (todavía puede ser un stub): " + e);
    }
  });
}
