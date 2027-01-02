/* Atelier Patines — logique front-end */

let PRODUCTS = [];
let RECIPES = [];
let CATEGORIES = [];
let editingProductId = null;
let editingRecipeId = null;

const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g,
  (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function fmtDrying(min) {
  if (!min || min <= 0) return "";
  if (min < 60) return `séchage ${min} min`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return `séchage ${h} h${m ? " " + m + " min" : ""}`;
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 2600);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) throw new Error(`Erreur serveur ${res.status} sur ${path}`);
  return res.status === 204 ? null : res.json();
}

/* Toute erreur non gérée s'affiche à l'écran au lieu de rester silencieuse. */
window.addEventListener("unhandledrejection", (e) => {
  toast("⚠️ " + (e.reason?.message || "Erreur inattendue"));
});
window.addEventListener("error", (e) => {
  toast("⚠️ " + (e.message || "Erreur inattendue"));
});

/* --------------------------- Onglets --------------------------- */

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(`#tab-${btn.dataset.tab}`).classList.add("active");
  });
});

/* --------------------------- Produits --------------------------- */

async function loadProducts() {
  PRODUCTS = await api("/api/products");
  renderProducts();
  renderShopping();
}

function renderProducts() {
  const q = ($("#product-search").value || "").toLowerCase();
  const list = PRODUCTS.filter(
    (p) => !q || (p.name + p.category + p.description + p.tags).toLowerCase().includes(q)
  );
  $("#products-list").innerHTML = list.length
    ? list.map((p) => `
      <div class="card">
        <h3>${esc(p.name)}</h3>
        <div><span class="badge ${p.in_stock ? "" : "warn"}">${stockLabel(p)}</span>
        <span class="badge">${esc(p.category)}</span><span class="badge">unité : ${esc(p.unit)}</span>
        ${p.drying_minutes ? `<span class="badge">séchage ${p.drying_minutes} min</span>` : ""}</div>
        <p class="muted" style="margin-top:.5rem">${esc(p.description)}</p>
        ${p.safety && p.safety !== "—" ? `<p class="muted" style="margin-top:.4rem">⚠️ ${esc(p.safety)}</p>` : ""}
        ${p.advice ? `<p class="muted" style="margin-top:.4rem">🖌️ ${esc(p.advice)}</p>` : ""}
        <div class="card-actions">
          <button class="btn small" onclick='openProductModal(${JSON.stringify(p.id)})'>Modifier</button>
          <button class="btn small" onclick='toggleStock(${p.id})'>${p.in_stock ? "Marquer épuisé" : "De retour en stock"}</button>
          <button class="btn small danger" onclick='deleteProduct(${p.id})'>Supprimer</button>
        </div>
      </div>`).join("")
    : `<p class="muted">Aucun produit trouvé. Ajoutez-en un avec « + Nouveau produit ».</p>`;
}

function stockLabel(p) {
  if (p.in_stock) return p.stock_quantity != null ? `✔ en stock (${p.stock_quantity} ${p.unit})` : "✔ en stock";
  return "✘ épuisé — liste de courses";
}

async function toggleStock(id) {
  const p = PRODUCTS.find((x) => x.id === id);
  if (!p) return;
  await api(`/api/products/${id}/stock`, { method: "PUT", body: { in_stock: !p.in_stock } });
  await loadProducts();
  toast(p.in_stock ? "Produit marqué épuisé (ajouté à la liste de courses)." : "Produit de retour en stock.");
}

/* --------------------------- Liste de courses --------------------------- */

function renderShopping() {
  const list = PRODUCTS.filter((p) => !p.in_stock);
  $("#shopping-list").innerHTML = list.length
    ? list.map((p) => `
      <div class="card">
        <h3>${esc(p.name)}</h3>
        <div><span class="badge">${esc(p.category)}</span><span class="badge">unité : ${esc(p.unit)}</span></div>
        ${p.advice ? `<p class="muted" style="margin-top:.5rem">🖌️ ${esc(p.advice)}</p>` : ""}
        <div class="card-actions">
          <input type="number" min="0" step="0.1" id="buy-qty-${p.id}" placeholder="Qté achetée" style="width:7.5rem">
          <button class="btn small primary" onclick='purchaseProduct(${p.id})'>✓ Acheté</button>
          <button class="btn small" onclick='backToStock(${p.id})'>Retrouvé en stock</button>
        </div>
      </div>`).join("")
    : `<p class="muted">Rien à acheter : tous les produits de la banque sont en stock.</p>`;
  updateShoppingSelect();
}

function updateShoppingSelect() {
  const avail = PRODUCTS.filter((p) => p.in_stock);
  $("#add-to-list").innerHTML = avail.map((p) =>
    `<option value="${p.id}">${esc(p.name)} — ${esc(p.category)}</option>`).join("");
  $("#add-to-list").disabled = !avail.length;
}

async function addToShoppingList() {
  const id = parseInt($("#add-to-list").value);
  if (!id) return toast("Aucun produit disponible à ajouter.");
  await api(`/api/products/${id}/stock`, { method: "PUT", body: { in_stock: false } });
  await loadProducts();
  toast("Produit ajouté à la liste de courses.");
}

async function purchaseProduct(id) {
  const qtyEl = document.getElementById(`buy-qty-${id}`);
  const qty = qtyEl && qtyEl.value !== "" ? parseFloat(qtyEl.value) : null;
  await api(`/api/products/${id}/stock`, { method: "PUT", body: { in_stock: true, stock_quantity: qty } });
  await loadProducts();
  toast("Achat enregistré : produit de retour en stock.");
}

async function backToStock(id) {
  await api(`/api/products/${id}/stock`, { method: "PUT", body: { in_stock: true } });
  await loadProducts();
  toast("Produit de retour en stock.");
}

/* --------------------- Fiche d'inventaire complète --------------------- */

function fmtQty(q) {
  return Number(q).toLocaleString("fr-FR", { maximumFractionDigits: 2 });
}

function fmtStockWithConversion(p) {
  if (!p.in_stock) return "épuisé";
  if (p.stock_quantity == null) return "en stock (quantité non précisée)";
  const q = Number(p.stock_quantity);
  if (p.unit === "ml") {
    const l = (q / 1000).toLocaleString("fr-FR", { maximumFractionDigits: 3 });
    return `${fmtQty(q)} ml (${l} L)`;
  }
  if (q >= 1000) return `${fmtQty(q)} g (${(q / 1000).toLocaleString("fr-FR")} kg)`;
  return `${fmtQty(q)} g`;
}

function inventoryByCategory() {
  const groups = {};
  PRODUCTS.forEach((p) => {
    (groups[p.category] = groups[p.category] || []).push(p);
  });
  return groups;
}

function buildInventoryHTML() {
  const groups = inventoryByCategory();
  const sections = Object.keys(groups).sort().map((cat) => {
    const rows = groups[cat].map((p) => `
      <tr>
        <td>${esc(p.name)}</td>
        <td>${esc(p.unit)}</td>
        <td>${fmtStockWithConversion(p)}</td>
        <td></td>
        <td></td>
      </tr>`).join("");
    return `<tr><td colspan="5" style="background:#e8dcc4;font-weight:bold">${esc(cat)}</td></tr>${rows}`;
  }).join("");
  const nb = PRODUCTS.length;
  const nbEpuises = PRODUCTS.filter((p) => !p.in_stock).length;
  return `<div class="fiche">
    <h1>Inventaire de l'atelier</h1>
    <p class="fiche-sub">Banque de produits — ${nb} références${nbEpuises ? `, dont ${nbEpuises} épuisée(s)` : ""} —
    ${new Date().toLocaleDateString("fr-FR")}</p>
    <h2>Stock par produit</h2>
    <table>
      <tr><th>Produit</th><th>Unité</th><th>En stock (conversion)</th><th style="width:22%">Quantité relevée</th><th style="width:22%">Observations</th></tr>
      ${sections}
    </table>
    <p class="fiche-foot">Atelier Patines — liquides en ml et L, poudres en g (et kg au-delà de 1000 g).
    Notez les quantités réellement pesées ou mesurées, puis mettez à jour l'application
    (🧪 Banque de produits → Modifier → Quantité en stock).</p>
  </div>`;
}

function printInventory() {
  if (!PRODUCTS.length) return toast("La banque de produits est vide.");
  $("#print-area").innerHTML = buildInventoryHTML();
  document.body.classList.add("printing");
  window.print();
  setTimeout(() => document.body.classList.remove("printing"), 400);
}

function exportInventory() {
  if (!PRODUCTS.length) return toast("La banque de produits est vide.");
  const groups = inventoryByCategory();
  const lines = [];
  lines.push("INVENTAIRE DE L'ATELIER — Atelier Patines");
  lines.push(`Date : ${new Date().toLocaleDateString("fr-FR")}`);
  lines.push("=".repeat(60));
  Object.keys(groups).sort().forEach((cat) => {
    lines.push("");
    lines.push(`--- ${cat.toUpperCase()} ---`);
    groups[cat].forEach((p) => {
      const etat = fmtStockWithConversion(p);
      lines.push(`  - ${p.name} [${p.unit}] : ${etat}`);
      lines.push(`      relevé : ______________   observations : ______________`);
    });
  });
  lines.push("");
  lines.push("-".repeat(60));
  lines.push("Liquides en ml et L — poudres en g (kg au-delà de 1000 g)");
  const blob = new Blob(["\ufeff" + lines.join("\n")], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "inventaire-atelier.txt";
  a.click();
  URL.revokeObjectURL(a.href);
  toast("Inventaire exporté (fichier texte).");
}

function printShoppingList() {
  const list = PRODUCTS.filter((p) => !p.in_stock);
  if (!list.length) return toast("La liste de courses est vide.");
  const rows = list.map((p) =>
    `<tr><td>${esc(p.name)}</td><td>${esc(p.category)}</td><td>${esc(p.unit)}</td><td style="width:4rem"></td><td style="width:6rem"></td></tr>`).join("");
  $("#print-area").innerHTML = `<div class="fiche">
    <h1>Liste de courses</h1>
    <p class="fiche-sub">Produits à acheter pour l'atelier — ${new Date().toLocaleDateString("fr-FR")}</p>
    <h2>Produits épuisés (${list.length})</h2>
    <table>
      <tr><th>Produit</th><th>Catégorie</th><th>Unité</th><th>Qté achetée</th><th>Prix (€)</th></tr>
      ${rows}
      <tr><td colspan="4" style="text-align:right"><strong>TOTAL estimé</strong></td><td></td></tr>
    </table>
    <p class="fiche-foot">Atelier Patines — notez les prix à la main pour chiffrer vos dépenses,
    puis cochez les quantités achetées dans l'application (« ✓ Acheté ») pour remettre les produits en stock.</p>
  </div>`;
  document.body.classList.add("printing");
  window.print();
  setTimeout(() => document.body.classList.remove("printing"), 400);
}

function openProductModal(id = null) {
  editingProductId = id;
  const p = id ? PRODUCTS.find((x) => x.id === id) : null;
  $("#product-modal-title").textContent = p ? "Modifier le produit" : "Nouveau produit";
  $("#p-name").value = p?.name ?? "";
  $("#p-category").innerHTML = CATEGORIES.map(
    (c) => `<option ${p && p.category === c ? "selected" : ""}>${esc(c)}</option>`).join("");
  $("#p-unit").value = p?.unit ?? "ml";
  $("#p-desc").value = p?.description ?? "";
  $("#p-safety").value = p?.safety ?? "";
  $("#p-advice").value = p?.advice ?? "";
  $("#p-drying").value = p?.drying_minutes ?? 30;
  $("#p-tags").value = p?.tags ?? "";
  $("#p-instock").checked = p ? !!p.in_stock : true;
  $("#p-stockqty").value = p?.stock_quantity ?? "";
  $("#product-modal").classList.remove("hidden");
}

async function saveProduct() {
  const name = $("#p-name").value.trim();
  if (!name) return toast("Le nom du produit est obligatoire.");
  const body = {
    name,
    category: $("#p-category").value,
    unit: $("#p-unit").value,
    description: $("#p-desc").value,
    safety: $("#p-safety").value,
    advice: $("#p-advice").value,
    drying_minutes: parseInt($("#p-drying").value) || 0,
    tags: $("#p-tags").value,
    in_stock: $("#p-instock").checked,
    stock_quantity: $("#p-stockqty").value === "" ? null : parseFloat($("#p-stockqty").value),
  };
  if (editingProductId) {
    await api(`/api/products/${editingProductId}`, { method: "PUT", body });
  } else {
    await api("/api/products", { method: "POST", body });
  }
  closeModals();
  await loadProducts();
  toast("Produit enregistré.");
}

async function deleteProduct(id) {
  if (!confirm("Supprimer ce produit de la banque ?")) return;
  await api(`/api/products/${id}`, { method: "DELETE" });
  await loadProducts();
  toast("Produit supprimé.");
}

/* --------------------------- Recettes --------------------------- */

async function loadRecipes() {
  RECIPES = await api("/api/recipes");
  renderRecipes();
}

function totalQty(ingredients) {
  return ingredients.reduce((s, i) => s + (parseFloat(i.quantity) || 0), 0);
}

function pct(quantity, total) {
  if (!total) return 0;
  return Math.round((quantity / total) * 1000) / 10;
}

function renderRecipes() {
  const q = ($("#recipe-search").value || "").toLowerCase();
  const list = RECIPES.filter(
    (r) => !q || (r.name + r.effect + r.description).toLowerCase().includes(q)
  );
  $("#recipes-list").innerHTML = list.length
    ? list.map((r) => recipeCard(r)).join("")
    : `<p class="muted">Aucune recette trouvée. Créez-en une avec « + Nouvelle recette » ou utilisez le Générateur.</p>`;
}

function recipeCard(r) {
  const total = totalQty(r.ingredients);
  const bars = r.ingredients.map((i) => {
    const p = pct(i.quantity, total);
    return `<div class="pct-row">
      <span class="pct-bar" style="width:${Math.max(p, 1.5)}%"></span>
      <span class="pct-name">${esc(i.name)}</span>
      <span class="pct-val">${esc(i.quantity)} ${esc(i.unit)} · ${p} %</span>
    </div>`;
  }).join("");
  const steps = r.steps.map((s, n) =>
    `<li>${esc(s.text)}${s.drying_minutes ? ` <span class="dry">⏳ ${fmtDrying(s.drying_minutes)}</span>` : ""}</li>`
  ).join("");
  return `<div class="card">
    <h3>${esc(r.name)}</h3>
    <div><span class="badge">pour 100 ml</span>
      <span class="badge">${r.source === "custom" ? "recette perso" : r.source === "generated" ? "générée" : "exemple"}</span></div>
    ${r.description ? `<p class="muted" style="margin-top:.5rem">${esc(r.description)}</p>` : ""}
    <details class="recipe-details">
      <summary>Détail de la recette</summary>
      <div style="margin-top:.6rem">${bars}</div>
      ${r.advice ? `<p class="muted" style="margin-top:.6rem">💡 ${esc(r.advice)}</p>` : ""}
      <ol class="steps-list">${steps}</ol>
    </details>
    <div class="card-actions">
      <button class="btn small" onclick='openRecipeModal(${JSON.stringify(r.id)})'>Modifier</button>
      <button class="btn small" onclick='printRecipe(${JSON.stringify(r.id)})' title="Imprimer la fiche recette (ou enregistrer en PDF)">🖨️ Imprimer</button>
      <button class="btn small" onclick='exportRecipe(${JSON.stringify(r.id)})' title="Télécharger la fiche en fichier texte">⬇️ Exporter</button>
      <button class="btn small danger" onclick='deleteRecipe(${r.id})'>Supprimer</button>
    </div>
  </div>`;
}

function addIngredientRow(ing = { product_id: null, name: "", quantity: "", unit: "ml", note: "" }) {
  const options = PRODUCTS.map((p) =>
    `<option value="${p.id}" data-name="${esc(p.name)}" data-unit="${esc(p.unit)}"
      ${ing.product_id === p.id ? "selected" : ""}>${esc(p.name)}</option>`).join("");
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><select class="ing-product"><option value="">— produit libre —</option>${options}</select></td>
    <td class="qty-col"><input type="number" step="0.1" min="0" class="ing-qty" value="${ing.quantity}"></td>
    <td class="unit-col"><select class="ing-unit"><option ${ing.unit === "ml" ? "selected" : ""}>ml</option><option ${ing.unit === "g" ? "selected" : ""}>g</option></select></td>
    <td><input type="text" class="ing-note" value="${esc(ing.note || "")}"></td>
    <td class="ing-pct muted">—</td>
    <td><button class="btn small danger" onclick="this.closest('tr').remove();updatePcts()">✕</button></td>`;
  tr.querySelector(".ing-product").addEventListener("change", (e) => {
    const opt = e.target.selectedOptions[0];
    if (opt?.dataset.unit) tr.querySelector(".ing-unit").value = opt.dataset.unit;
    if (!tr.querySelector(".ing-note").value && opt?.dataset.name && !e.target.value) {
      tr.querySelector(".ing-note").value = opt.dataset.name;
    }
    if (e.target.value) tr.querySelector(".ing-note").value = "";
  });
  tr.querySelector(".ing-qty").addEventListener("input", updatePcts);
  $("#r-ingredients").appendChild(tr);
  updatePcts();
}

function addStepRow(step = { text: "", drying_minutes: 30 }) {
  const div = document.createElement("div");
  div.className = "step-row";
  div.innerHTML = `<span class="num"></span>
    <input type="text" class="step-text" placeholder="Décrire l'étape d'application…" value="${esc(step.text)}">
    <input type="number" class="step-dry" min="0" value="${step.drying_minutes ?? 0}" title="Temps de séchage après cette étape (min)">
    <span class="dry-label">min de séchage</span>
    <button class="btn small danger" onclick="this.closest('.step-row').remove();renumberSteps()">✕</button>`;
  $("#r-steps").appendChild(div);
  renumberSteps();
}

function renumberSteps() {
  document.querySelectorAll("#r-steps .step-row .num").forEach((el, i) => (el.textContent = (i + 1) + "."));
}

function updatePcts() {
  const rows = [...document.querySelectorAll("#r-ingredients tr")];
  const total = rows.reduce((s, tr) =>
    s + (parseFloat(tr.querySelector(".ing-qty").value) || 0), 0);
  rows.forEach((tr) => {
    const qty = parseFloat(tr.querySelector(".ing-qty").value) || 0;
    tr.querySelector(".ing-pct").textContent = total ? pct(qty, total) + " %" : "—";
  });
}

function openRecipeModal(id = null) {
  editingRecipeId = id;
  const r = id ? RECIPES.find((x) => x.id === id) : null;
  $("#recipe-modal-title").textContent = r ? "Modifier la recette" : "Nouvelle recette";
  $("#r-name").value = r?.name ?? "";
  $("#r-desc").value = r?.description ?? "";
  $("#r-advice").value = r?.advice ?? "";
  $("#r-ingredients").innerHTML = "";
  $("#r-steps").innerHTML = "";
  if (r) {
    r.ingredients.forEach((i) => addIngredientRow(i));
    r.steps.forEach((s) => addStepRow(s));
  } else {
    addIngredientRow();
    addStepRow();
  }
  $("#recipe-modal").classList.remove("hidden");
}

async function saveRecipe() {
  const name = $("#r-name").value.trim();
  if (!name) return toast("Le nom de la recette est obligatoire.");
  const ingredients = [...document.querySelectorAll("#r-ingredients tr")].map((tr) => {
    const sel = tr.querySelector(".ing-product");
    const pid = sel.value ? parseInt(sel.value) : null;
    const pname = pid ? sel.selectedOptions[0].dataset.name : tr.querySelector(".ing-note").value || "Produit libre";
    return {
      product_id: pid,
      name: pname,
      quantity: parseFloat(tr.querySelector(".ing-qty").value) || 0,
      unit: tr.querySelector(".ing-unit").value,
      note: tr.querySelector(".ing-note").value,
    };
  }).filter((i) => i.quantity > 0);
  if (!ingredients.length) return toast("Ajoutez au moins un ingrédient avec une quantité.");
  const steps = [...document.querySelectorAll("#r-steps .step-row")].map((row) => ({
    text: row.querySelector(".step-text").value.trim(),
    drying_minutes: parseInt(row.querySelector(".step-dry").value) || 0,
  })).filter((s) => s.text);
  const body = {
    name,
    effect: name,
    description: $("#r-desc").value,
    advice: $("#r-advice").value,
    ingredients,
    steps,
  };
  if (editingRecipeId) {
    await api(`/api/recipes/${editingRecipeId}`, { method: "PUT", body });
  } else {
    await api("/api/recipes", { method: "POST", body });
  }
  closeModals();
  await loadRecipes();
  toast("Recette enregistrée.");
}

async function deleteRecipe(id) {
  if (!confirm("Supprimer cette recette ?")) return;
  await api(`/api/recipes/${id}`, { method: "DELETE" });
  await loadRecipes();
  toast("Recette supprimée.");
}

/* --------------------------- Générateur --------------------------- */

async function loadEffects() {
  const effects = await api("/api/effects");
  $("#effect-select").innerHTML = effects.map((e) => `<option>${esc(e)}</option>`).join("");
}

async function generate(save) {
  const effect = $("#effect-select").value;
  if (!effect) return toast("Choisissez un type de patine.");
  try {
    const recipe = await api("/api/generate", { method: "POST", body: { effect, save } });
    renderGeneratorResult(recipe, save);
    if (save) {
      await loadRecipes();
      toast("Recette générée et enregistrée dans vos recettes.");
    }
  } catch (e) {
    toast("Erreur lors de la génération.");
  }
}

function renderGeneratorResult(r, saved) {
  const total = totalQty(r.ingredients);
  const bars = r.ingredients.map((i) => {
    const p = pct(i.quantity, total);
    return `<div class="pct-row">
      <span class="pct-bar" style="width:${Math.max(p, 1.5)}%; background:${i.product_id ? "var(--accent)" : "#c9a06a"}"></span>
      <span class="pct-name">${esc(i.name)}${i.product_id ? "" : ' <span class="badge warn">produit à ajouter</span>'}${i.product_id && i.in_stock === false ? ' <span class="badge warn">épuisé — liste de courses</span>' : ""}</span>
      <span class="pct-val">${esc(i.quantity)} ${esc(i.unit)} · ${p} %</span>
    </div>`;
  }).join("");
  const steps = r.steps.map((s) =>
    `<li>${esc(s.text)}${s.drying_minutes ? ` <span class="dry">⏳ ${fmtDrying(s.drying_minutes)}</span>` : ""}</li>`).join("");
  $("#generator-result").innerHTML = `<div class="card">
    <h3>${esc(r.name)} ${saved ? '<span class="badge">enregistrée</span>' : '<span class="badge">aperçu</span>'}</h3>
    <p class="muted" style="margin-top:.4rem">${esc(r.description)}</p>
    <div style="margin-top:.7rem">${bars}</div>
    ${r.advice ? `<p class="muted missing-note">⚠️ ${esc(r.advice)}</p>` : ""}
    <ol class="steps-list">${steps}</ol>
  </div>`;
}

/* --------------------- Impression & export des fiches --------------------- */

function findProductById(id) {
  return id ? PRODUCTS.find((p) => p.id === id) : null;
}

function buildFicheHTML(r) {
  const total = totalQty(r.ingredients);
  const rows = r.ingredients.map((i) => {
    const p = findProductById(i.product_id);
    return `<tr>
      <td>${esc(i.name)}</td>
      <td>${esc(i.quantity)} ${esc(i.unit)}</td>
      <td>${pct(i.quantity, total)} %</td>
      <td>${p && p.advice ? esc(p.advice) : (i.note ? esc(i.note) : "")}</td>
    </tr>`;
  }).join("");
  const steps = r.steps.map((s) =>
    `<li>${esc(s.text)}${s.drying_minutes ? ` <em>(⏳ ${fmtDrying(s.drying_minutes)})</em>` : ""}</li>`).join("");
  const warnings = [...new Set(r.ingredients
    .map((i) => findProductById(i.product_id))
    .filter((p) => p && p.safety && p.safety !== "—")
    .map((p) => p.safety))]
    .map((w) => `<p>⚠️ ${esc(w)}</p>`).join("");
  return `<div class="fiche">
    <h1>${esc(r.name)}</h1>
    <p class="fiche-sub">Fiche recette pour 100 ml${r.description ? " — " + esc(r.description) : ""}</p>
    <h2>Ingrédients</h2>
    <table>
      <tr><th>Produit</th><th>Quantité</th><th>Part</th><th>Conseil d'application</th></tr>
      ${rows}
    </table>
    ${r.advice ? `<p class="advice">💡 ${esc(r.advice)}</p>` : ""}
    ${warnings ? `<h2>Sécurité</h2><div class="warnings">${warnings}</div>` : ""}
    ${steps ? `<h2>Application</h2><ol>${steps}</ol>` : ""}
    <p class="fiche-foot">Atelier Patines — fiche générée le ${new Date().toLocaleDateString("fr-FR")}.
    Pourcentages calculés sur la somme des quantités. Précautions rappelées à titre indicatif.</p>
  </div>`;
}

function buildFicheText(r) {
  const total = totalQty(r.ingredients);
  const lines = [];
  lines.push(`FICHE RECETTE — ${r.name}`);
  lines.push(`Pour 100 ml${r.description ? " — " + r.description : ""}`);
  lines.push("=".repeat(60));
  lines.push("");
  lines.push("INGREDIENTS");
  r.ingredients.forEach((i) => {
    const p = findProductById(i.product_id);
    lines.push(`  - ${i.name} : ${i.quantity} ${i.unit}  (${pct(i.quantity, total)} %)`);
    if (p && p.advice) lines.push(`      conseil : ${p.advice}`);
    if (p && p.safety && p.safety !== "—") lines.push(`      sécurité : ${p.safety}`);
  });
  if (r.advice) { lines.push(""); lines.push(`CONSEILS : ${r.advice}`); }
  if (r.steps.length) {
    lines.push("");
    lines.push("APPLICATION");
    r.steps.forEach((s, n) => {
      lines.push(`  ${n + 1}. ${s.text}${s.drying_minutes ? `  [${fmtDrying(s.drying_minutes)}]` : ""}`);
    });
  }
  lines.push("");
  lines.push("-".repeat(60));
  lines.push(`Atelier Patines — fiche générée le ${new Date().toLocaleDateString("fr-FR")}`);
  return lines.join("\n");
}

function printRecipe(id) {
  const r = RECIPES.find((x) => x.id === id);
  if (!r) return;
  $("#print-area").innerHTML = buildFicheHTML(r);
  document.body.classList.add("printing");
  window.print();
  setTimeout(() => document.body.classList.remove("printing"), 400);
}

function exportRecipe(id) {
  const r = RECIPES.find((x) => x.id === id);
  if (!r) return;
  const slug = r.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  const blob = new Blob(["\ufeff" + buildFicheText(r)], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `fiche-${slug || "recette"}.txt`;
  a.click();
  URL.revokeObjectURL(a.href);
  toast("Fiche exportée (fichier texte). Usez du papier, l'atelier vous remercie !");
}

/* --------------------------- Divers --------------------------- */

function closeModals() {
  document.querySelectorAll(".modal").forEach((m) => m.classList.add("hidden"));
}
document.querySelectorAll(".modal").forEach((m) =>
  m.addEventListener("click", (e) => { if (e.target === m) closeModals(); }));
$("#recipe-search").addEventListener("input", renderRecipes);
$("#product-search").addEventListener("input", renderProducts);

(async function init() {
  CATEGORIES = await api("/api/categories");
  await Promise.all([loadProducts(), loadRecipes(), loadEffects()]);
  try {
    const v = await api("/api/version");
    $(".subtitle").textContent += ` — version ${v.version}`;
  } catch (e) { /* ancienne version du serveur : pas grave */ }
})();
