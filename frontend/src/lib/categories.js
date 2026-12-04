// Rótulos e ícones das 8 categorias (espelha domain/Categories.java no backend).
export const CATEGORIES = [
  { id: 'ARTES_VISUAIS', label: 'Artes Visuais', icon: '🎨' },
  { id: 'ARTES_CENICAS', label: 'Artes Cênicas', icon: '🎭' },
  { id: 'MUSICA', label: 'Música', icon: '🎵' },
  { id: 'AUDIOVISUAL', label: 'Audiovisual', icon: '🎬' },
  { id: 'LITERATURA', label: 'Literatura', icon: '📚' },
  { id: 'ARTESANATO', label: 'Artesanato', icon: '🏺' },
  { id: 'ARTE_DIGITAL', label: 'Arte Digital', icon: '💻' },
  { id: 'PATRIMONIO', label: 'Patrimônio', icon: '🏛️' },
];

const BY_ID = Object.fromEntries(CATEGORIES.map((c) => [c.id, c]));

/** "ARTES_VISUAIS" -> "Artes Visuais" (cai no próprio valor se desconhecido). */
export const categoryLabel = (id) => BY_ID[id]?.label || id || '';
export const categoryIcon = (id) => BY_ID[id]?.icon || '🎭';
