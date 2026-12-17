export type Variante = {
  id: number; talla: string; color: string; precio_centimos: number;
  fisico: number; reservado: number; disponible: number;
};
export type Producto = {
  slug: string; nombre: string; descripcion: string; familia: string;
  arte: string; variantes: Variante[];
};
export type Pedido = {
  id: string; estado: 'PENDIENTE_PAGO' | 'PAGADO' | 'PAGO_EN_REVISION'; total_centimos: number;
  lineas: { variante_id: number; nombre: string; talla: string; color: string; cantidad: number; precio_centimos: number }[];
  pago: { importe_centimos: number; estado: 'APROBADO' | 'RECIBIDO_SIN_STOCK'; incidencia: string | null } | null;
};

export class ErrorApi extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body != null) headers.set('Content-Type', 'application/json');
  const respuesta = await fetch('/api' + path, { ...options, headers });
  const data = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    const mensaje = typeof data?.detail === 'string' ? data.detail : 'Revisa las cantidades e inténtalo de nuevo.';
    throw new ErrorApi(respuesta.status, mensaje);
  }
  return data as T;
}

const claveSesion = 'firered-muestra-sesion';
let alta: Promise<string> | undefined;

export function reiniciarSesion() {
  sessionStorage.removeItem(claveSesion);
}

function token(): Promise<string> {
  const anterior = sessionStorage.getItem(claveSesion);
  if (anterior) return Promise.resolve(anterior);
  alta ??= api<{ token: string }>('/sesiones', { method: 'POST' }).then(datos => {
    sessionStorage.setItem(claveSesion, datos.token);
    return datos.token;
  }).finally(() => { alta = undefined; });
  return alta;
}

export async function privado<T>(path: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers);
  headers.set('Authorization', 'Bearer ' + await token());
  try {
    return await api<T>(path, { ...options, headers });
  } catch (error) {
    if (error instanceof ErrorApi && error.status === 401) reiniciarSesion();
    throw error;
  }
}

const moneda = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });
export const soles = (centimos: number) => moneda.format(centimos / 100);
export const mensaje = (error: unknown) => (
  error instanceof ErrorApi ? error.message : 'No pudimos conectar con la muestra. Comprueba que siga abierta.'
);
