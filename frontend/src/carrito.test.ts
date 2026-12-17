import { describe, expect, it } from 'vitest';
import { cambiar, total, type Item } from './carrito';

const casaca: Item = {
  variante_id: 1, nombre: 'Casaca Alba', slug: 'casaca-alba', arte: 'casaca',
  talla: 'M', color: 'Rosa antiguo', cantidad: 1, precio_centimos: 14900,
};

describe('Carrito de la muestra', () => {
  it('sustituye la cantidad de una variante y calcula en céntimos', () => {
    const items = cambiar([casaca], casaca, 2);
    expect(items).toHaveLength(1);
    expect(total(items)).toBe(29800);
    expect(casaca.cantidad).toBe(1);
  });
  it('retira una variante sin cambiar las demás', () => {
    const otra = { ...casaca, variante_id: 2, talla: 'L' };
    expect(cambiar([casaca, otra], casaca, 0)).toEqual([otra]);
  });
  it.each([-1, 0.5, 21, NaN])('rechaza la cantidad %s', cantidad => {
    expect(() => cambiar([casaca], casaca, cantidad)).toThrow();
  });
});
