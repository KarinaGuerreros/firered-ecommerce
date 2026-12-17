import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, mensaje, soles, type Producto, type Variante } from './api';

export function useDatos<T>(path: string, leer: (path: string, options?: RequestInit) => Promise<T> = api) {
  const [datos, setDatos] = useState<T>();
  const [error, setError] = useState('');
  useEffect(() => {
    const controlador = new AbortController();
    setDatos(undefined);
    setError('');
    leer(path, { signal: controlador.signal }).then(setDatos).catch(e => {
      if (!controlador.signal.aborted) setError(mensaje(e));
    });
    return () => controlador.abort();
  }, [path, leer]);
  return { datos, error, setDatos };
}

export function Ilustracion({ arte, className = '' }: { arte: string; className?: string }) {
  return <div className={'arte arte-' + arte + ' ' + className} aria-hidden="true">
    <span className="halo" /><span className="dibujo"><i /><b /><em /></span>
  </div>;
}

export function Catalogo() {
  const { datos, error } = useDatos<Producto[]>('/catalogo');
  const [familia, setFamilia] = useState('Todo');
  const familias = ['Todo', ...new Set(datos?.map(p => p.familia))];
  const visibles = datos?.filter(p => familia === 'Todo' || p.familia === familia);

  return <>
    <section className="hero">
      <div className="hero-texto">
        <p className="ceja">FireRed · Ropa y arte</p>
        <h1>Piezas para usar<br /><em>y guardar.</em></h1>
        <p className="bajada">Explora el catálogo, elige una variante y recorre una compra ficticia.</p>
        <a className="boton" href="#catalogo">Explorar la colección <span aria-hidden="true">↓</span></a>
      </div>
      <Ilustracion arte="casaca" className="arte-portada" />
    </section>
    <section id="catalogo" className="catalogo" aria-labelledby="titulo-catalogo">
      <div className="cabecera-seccion">
        <h2 id="titulo-catalogo">La colección</h2>
        <div className="filtros" aria-label="Filtrar por categoría">
          {familias.map(f => <button key={f} type="button" aria-pressed={f === familia}
            onClick={() => setFamilia(f)}>{f}</button>)}
        </div>
      </div>
      {error && <p className="aviso" role="alert">{error}</p>}
      {!datos && !error && <p role="status">Cargando catálogo…</p>}
      {visibles?.length === 0 && <p className="vacio">La colección aún no tiene productos en esta categoría.</p>}
      <div className="tarjetas">
        {visibles?.map(p => {
          const disponibles = p.variantes.reduce((n, v) => n + v.disponible, 0);
          return <article className="tarjeta" key={p.slug}>
            <Link to={'/producto/' + p.slug} aria-label={'Ver ' + p.nombre}>
              <Ilustracion arte={p.arte} />
              <div className="tarjeta-texto"><span className="familia">{p.familia}</span>
                <div className="tarjeta-titulo"><h3>{p.nombre}</h3>
                  <span>{soles(Math.min(...p.variantes.map(v => v.precio_centimos)))}</span></div>
                <p>{disponibles > 0 ? 'Disponible' : 'Agotado'}<span className="flecha" aria-hidden="true">↗</span></p>
              </div>
            </Link>
          </article>;
        })}
      </div>
    </section>
  </>;
}

export function Detalle({ agregar }: { agregar: (p: Producto, v: Variante, cantidad: number) => void }) {
  const { slug } = useParams();
  const { datos, error } = useDatos<Producto>('/catalogo/' + encodeURIComponent(slug ?? ''));
  const [elegida, setElegida] = useState(0);
  const [cantidad, setCantidad] = useState(1);
  const [aviso, setAviso] = useState('');
  const variante = datos?.variantes.find(v => v.id === elegida);
  const limite = Math.min(variante?.disponible ?? 0, 20);

  return <section className="interior">
    <Link className="regresar" to="/">← Volver al catálogo</Link>
    {error && <p className="aviso" role="alert">{error}</p>}
    {!datos && !error && <p role="status">Cargando producto…</p>}
    {datos && <div className="detalle">
      <Ilustracion arte={datos.arte} />
      <div className="detalle-texto">
        <p className="ceja">{datos.familia}</p><h1>{datos.nombre}</h1>
        <p className="precio">{soles(variante?.precio_centimos ?? datos.variantes[0].precio_centimos)}</p>
        <p>{datos.descripcion}</p>
        <form onSubmit={e => {
          e.preventDefault();
          if (!variante || !Number.isInteger(cantidad) || cantidad < 1 || cantidad > limite) return;
          try { agregar(datos, variante, cantidad); setAviso('Producto añadido al carrito.'); }
          catch { setAviso('La cantidad en tu carrito supera las unidades disponibles.'); }
        }}>
          <label>Variante<select required value={elegida || ''} onChange={e => {
            setElegida(Number(e.target.value)); setCantidad(1); setAviso('');
          }}>
            <option value="" disabled>Elige talla y color</option>
            {datos.variantes.map(v => <option key={v.id} value={v.id}>
              {v.talla} · {v.color}{v.disponible === 0 ? ' · Agotada' : ''}
            </option>)}
          </select></label>
          {variante && <p className="disponibilidad" role="status">{variante.disponible === 0
            ? 'Variante agotada' : variante.disponible === 1 ? '1 unidad disponible' : `${variante.disponible} unidades disponibles`}</p>}
          <label className="cantidad">Cantidad<input type="number" min="1" max={Math.max(1, limite)} required
            value={cantidad || ''} onChange={e => setCantidad(Number(e.target.value))} /></label>
          <button className="boton" disabled={limite === 0}>Añadir al carrito</button>
        </form>
        {aviso && <p className="disponibilidad" role="status">{aviso} <Link to="/carrito">Ver carrito</Link></p>}
      </div>
    </div>}
  </section>;
}
