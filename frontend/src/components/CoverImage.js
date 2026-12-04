import React, { useState } from 'react';

const ICONS = {
  ARTES_VISUAIS: '🎨', ARTES_CENICAS: '🎭', MUSICA: '🎵', AUDIOVISUAL: '🎬',
  LITERATURA: '📚', ARTESANATO: '🏺', ARTE_DIGITAL: '💻', PATRIMONIO: '🏛️',
};

/**
 * Capa da obra com plano B: sem URL ou se a imagem falhar ao carregar
 * (serviço fora do ar, link quebrado), mostra um fundo da marca com o ícone
 * da categoria em vez do ícone de imagem quebrada do navegador.
 */
const CoverImage = ({ src, alt, categoria, className = '', iconClassName = 'text-6xl' }) => {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div className={`bg-gradient-to-br from-verde-600 to-verde-400 flex items-center justify-center ${className}`}>
        <span className={`text-white ${iconClassName}`} aria-hidden="true">{ICONS[categoria] || '🎭'}</span>
      </div>
    );
  }
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className={`object-cover ${className}`}
    />
  );
};

export default CoverImage;
