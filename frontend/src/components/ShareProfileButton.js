import React, { useState } from 'react';
import { Button } from './ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Input } from './ui/input';
import { Share2, Copy, Check } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import api from '../api/mecenas';

const SocialBtn = ({ href, label, color, onClick }) => (
  <a
    href={href}
    target="_blank"
    rel="noopener noreferrer"
    onClick={onClick}
    className={`flex items-center justify-center gap-2 px-4 py-2 rounded-lg text-white text-sm font-medium transition-transform hover:scale-105 ${color}`}
  >
    {label}
  </a>
);

export const ShareProfileButton = ({ handle, authorName }) => {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [link, setLink] = useState('');
  const [copied, setCopied] = useState(false);

  const buildLink = async () => {
    const origin = window.location.origin;
    let ref = '';
    if (user) {
      try {
        const { data } = await api.get('/me/referral-code');
        ref = data.code;
      } catch (err) {
        // Ainda sem código (usuário recém criado, falha de rede) — segue sem ref
        console.warn('Referral code fetch failed:', err?.message);
      }
    }
    const params = new URLSearchParams();
    if (ref) {
      params.set('ref', ref);
      params.set('utm_source', 'referral');
      params.set('utm_medium', 'share-profile');
    }
    const qs = params.toString();
    return `${origin}/@${handle}${qs ? `?${qs}` : ''}`;
  };

  const openDialog = async () => {
    const l = await buildLink();
    setLink(l);
    setOpen(true);
    setCopied(false);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      toast.success('Link copiado!');
      setTimeout(() => setCopied(false), 2500);
    } catch (err) {
      console.error('Clipboard write failed:', err);
      toast.error('Falha ao copiar');
    }
  };

  const nativeShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: `${authorName} no Mecenas`,
          text: `Conheça o trabalho de ${authorName} e apoie a arte brasileira`,
          url: link,
        });
      } catch (err) {
        // AbortError é normal (usuário cancelou); outros erros logamos
        if (err?.name !== 'AbortError') {
          console.warn('Native share failed:', err);
        }
      }
    } else {
      handleCopy();
    }
  };

  const encoded = encodeURIComponent(link);
  const msg = encodeURIComponent(`Conheça ${authorName} no Mecenas e apoie a arte brasileira:`);

  return (
    <>
      <Button
        variant="outline"
        onClick={openDialog}
        className="gap-2"
        data-testid="share-profile-btn"
      >
        <Share2 className="w-4 h-4" /> Compartilhar
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-md" data-testid="share-profile-dialog">
          <DialogHeader>
            <DialogTitle>Compartilhar {authorName}</DialogTitle>
            <DialogDescription>
              {user
                ? 'Quando alguém apoiar via seu link, você ganha a conquista "Embaixador" 🎉'
                : '💡 Faça login para ganhar pontos e a conquista "Embaixador" quando amigos apoiarem via seu link'}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-2">
            <div className="flex gap-2">
              <Input value={link} readOnly className="font-mono text-xs" data-testid="share-link-input" />
              <Button onClick={handleCopy} variant="outline" size="icon" data-testid="copy-link-btn">
                {copied ? <Check className="w-4 h-4 text-green-600 dark:text-green-300" /> : <Copy className="w-4 h-4" />}
              </Button>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <SocialBtn
                href={`https://wa.me/?text=${msg}%20${encoded}`}
                label="WhatsApp"
                color="bg-green-600 hover:bg-green-700"
              />
              <SocialBtn
                href={`https://twitter.com/intent/tweet?text=${msg}&url=${encoded}`}
                label="Twitter/X"
                color="bg-black hover:bg-gray-800"
              />
              <SocialBtn
                href={`https://www.facebook.com/sharer/sharer.php?u=${encoded}`}
                label="Facebook"
                color="bg-blue-600 hover:bg-blue-700"
              />
            </div>

            {typeof navigator !== 'undefined' && navigator.share && (
              <Button onClick={nativeShare} variant="secondary" className="w-full">
                Mais opções…
              </Button>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
};
