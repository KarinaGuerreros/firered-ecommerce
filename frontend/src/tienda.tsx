import { useEffect, useState } from 'react';
import { Link, Route, Routes, useNavigate, useParams } from 'react-router-dom';
import { Catalogo, Detalle, Ilustracion, useDatos } from './catalogo';
import { cambiar, cargarCarrito, clavePedido, limpiarIntento, total, type Item } from './carrito';
import { mensaje, privado, soles, type Pedido, type Producto, type Variante } from './api';

function Carrito({ items, editar, vaciar }: { items: Item[]; editar: (i: Item, n: number) => void; vaciar: () => void }) {
  const nav = useNavigate();
  const [error, setError] = useState('');
  const [ocupado, setOcupado] = useState(false);

  async function crear() {
    setOcupado(true);
    setError('');
    try {
      const pedido = await privado<Pedido>('/pedidos', {
        method: 'POST', headers: { 'Idempotency-Key': clavePedido(items) },
        body: JSON.stringify({ lineas: items.map(({ variante_id, cantidad, precio_centimos }) => ({
          variante_id, cantidad, precio_centimos,
        })) }),
      });
      vaciar();
      nav('/pedido/' + pedido.id);
    } catch (e) { setError(mensaje(e)); }
    finally { setOcupado(false); }
  }

  return <section className="interior"><Link className="regresar" to="/">← Seguir explorando</Link>
    <h1>Tu carrito</h1>
    {items.length === 0 ? <div className="vacio">
      <h2>Tu carrito está vacío</h2><Link className="boton" to="/">Explorar la colección</Link>
    </div> : <div className="compra-grid">
      <ul className="lineas">{items.map(item => <li key={item.variante_id}>
        <Ilustracion arte={item.arte} />
        <div><h2><Link to={'/producto/' + item.slug}>{item.nombre}</Link></h2>
          <p>{item.talla} · {item.color}</p>
          <label>Cantidad <select disabled={ocupado} value={item.cantidad}
            onChange={e => editar(item, Number(e.target.value))}>
            {Array.from({ length: 20 }, (_, i) => <option key={i} value={i + 1}>{i + 1}</option>)}
          </select></label>
          <button className="enlace" disabled={ocupado} onClick={() => editar(item, 0)}>Retirar</button>
        </div><strong>{soles(item.cantidad * item.precio_centimos)}</strong>
      </li>)}</ul>
      <aside className="resumen"><h2>Resumen</h2><div className="importe"><span>Total estimado</span><strong>{soles(total(items))}</strong></div>
        <p>El servidor vuelve a comprobar el precio y las existencias al registrar el pedido.</p>
        {error && <p className="aviso" role="alert">{error}</p>}
        <button className="boton" disabled={ocupado} onClick={crear}>{ocupado ? 'Registrando…' : 'Registrar pedido'}</button>
      </aside>
    </div>}
  </section>;
}

function EstadoPedido() {
  const { id } = useParams();
  const ruta = '/pedidos/' + encodeURIComponent(id ?? '');
  const { datos, error, setDatos } = useDatos<Pedido>(ruta, privado);
  const [aviso, setAviso] = useState('');
  const [ocupado, setOcupado] = useState(false);

  async function pagar() {
    setOcupado(true);
    setAviso('');
    try { setDatos(await privado<Pedido>(ruta + '/pago-simulado', { method: 'POST' })); }
    catch (e) { setAviso(mensaje(e)); }
    finally { setOcupado(false); }
  }

  const estados = { PENDIENTE_PAGO: 'Pendiente de pago ficticio', PAGADO: 'Pago ficticio confirmado',
    PAGO_EN_REVISION: 'Pago ficticio recibido sin stock' };

  return <section className="interior"><Link className="regresar" to="/">← Volver al catálogo</Link><h1>Tu pedido</h1>
    {error && <p className="aviso" role="alert">{error}</p>}
    {!error && !datos && <p role="status">Consultando el pedido…</p>}
    {datos && <div className="compra-grid">
      <div><p className={'estado ' + (datos.estado === 'PAGO_EN_REVISION' ? 'estado-incidencia' : '')} role="status">{estados[datos.estado]}</p>
        <ul className="lineas lineas-pedido">{datos.lineas.map(i => <li key={i.variante_id}>
          <div><h2>{i.nombre}</h2><p>{i.talla} · {i.color} · {i.cantidad} {i.cantidad === 1 ? 'unidad' : 'unidades'}</p></div>
          <strong>{soles(i.precio_centimos * i.cantidad)}</strong>
        </li>)}</ul>
      </div>
      <aside className="resumen"><h2>Pago de la muestra</h2>
        <div className="importe"><span>Total del pedido</span><strong>{soles(datos.total_centimos)}</strong></div>
        {datos.estado === 'PENDIENTE_PAGO' && <><p>Las unidades se intentan reservar al confirmar el cobro ficticio.</p>
          <button className="boton" disabled={ocupado} onClick={pagar}>{ocupado ? 'Confirmando…' : 'Confirmar pago ficticio'}</button></>}
        {datos.estado === 'PAGADO' && <p>Las unidades quedaron reservadas. El inventario físico sigue igual.</p>}
        {datos.pago?.incidencia && <p role="alert">{datos.pago.incidencia} El pedido quedó en revisión.</p>}
        {aviso && <p className="aviso" role="alert">{aviso}</p>}
      </aside>
    </div>}
  </section>;
}

export function Tienda() {
  const [items, setItems] = useState(cargarCarrito);
  useEffect(() => { sessionStorage.setItem('firered-muestra-carrito', JSON.stringify(items)); }, [items]);

  function agregar(p: Producto, v: Variante, n: number) {
    const acumulado = (items.find(i => i.variante_id === v.id)?.cantidad ?? 0) + n;
    if (acumulado > v.disponible) throw new Error('Cantidad superior a las existencias.');
    setItems(cambiar(items, {
      variante_id: v.id, nombre: p.nombre, slug: p.slug, arte: p.arte,
      talla: v.talla, color: v.color, cantidad: n, precio_centimos: v.precio_centimos,
    }, acumulado));
  }

  return <><a href="#contenido" className="salto">Saltar al contenido</a>
    <div className="declaracion">Muestra local · Productos y pagos ficticios</div>
    <header><div className="contenedor barra">
      <Link className="marca" to="/" aria-label="FireRed, inicio">Fire<span>Red</span><small>Ropa y arte</small></Link>
      <nav aria-label="Tienda"><Link to="/">Catálogo</Link><Link to="/carrito">Carrito <span className="contador">
        {items.reduce((n, item) => n + item.cantidad, 0)}</span></Link></nav>
    </div></header>
    <main className="contenedor" id="contenido">
      <Routes>
        <Route index element={<Catalogo />} />
        <Route path="/producto/:slug" element={<Detalle agregar={agregar} />} />
        <Route path="/carrito" element={<Carrito items={items}
          editar={(i, n) => setItems(prev => cambiar(prev, i, n))}
          vaciar={() => { limpiarIntento(); setItems([]); }} />} />
        <Route path="/pedido/:id" element={<EstadoPedido />} />
        <Route path="*" element={<section className="interior"><h1>Página no encontrada</h1><Link to="/">Volver al catálogo</Link></section>} />
      </Routes>
    </main>
    <footer><div className="contenedor"><span>FireRed · Ropa y arte</span><a href="/openapi.json">Consultar API</a></div></footer>
  </>;
}
