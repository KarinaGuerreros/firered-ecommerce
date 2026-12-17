export type Item = {
  variante_id: number; nombre: string; slug: string; arte: string;
  talla: string; color: string; cantidad: number; precio_centimos: number;
};

export function cambiar(items: Item[], item: Item, cantidad: number) {
  if (!Number.isInteger(cantidad) || cantidad < 0 || cantidad > 20) {
    throw new Error('La cantidad debe estar entre 0 y 20.');
  }
  const anteriores = items.filter(linea => linea.variante_id !== item.variante_id);
  return cantidad === 0 ? anteriores : [...anteriores, { ...item, cantidad }];
}

export function total(items: Item[]) {
  return items.reduce((suma, item) => suma + item.precio_centimos * item.cantidad, 0);
}

export function cargarCarrito() {
  try {
    const valor = JSON.parse(sessionStorage.getItem('firered-muestra-carrito') || '[]');
    return Array.isArray(valor) ? valor as Item[] : [];
  } catch {
    return [];
  }
}

export function clavePedido(items: Item[]) {
  const firma = JSON.stringify([...items].sort((a, b) => a.variante_id - b.variante_id).map(
    ({ variante_id, cantidad, precio_centimos }) => ({ variante_id, cantidad, precio_centimos }),
  ));
  const clave = 'firered-muestra-intento';
  try {
    const anterior = JSON.parse(sessionStorage.getItem(clave) || '{}');
    if (anterior.firma === firma && typeof anterior.id === 'string') return anterior.id as string;
  } catch {
    sessionStorage.removeItem(clave);
  }
  const id = crypto.randomUUID();
  sessionStorage.setItem(clave, JSON.stringify({ firma, id }));
  return id;
}

export function limpiarIntento() {
  sessionStorage.removeItem('firered-muestra-intento');
}
