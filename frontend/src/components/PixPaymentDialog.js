import React, { useEffect, useRef, useState } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { Copy, CheckCircle2, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { pledgesAPI } from '../api/mecenas';

/**
 * Exibe o QR code / copia-e-cola do PIX e faz polling do status do pledge.
 * Quando o webhook da Asaas confirma o pagamento, o pledge vira PAID e
 * chamamos onPaid() para atualizar a campanha.
 */
const PixPaymentDialog = ({ open, onOpenChange, pixData, onPaid }) => {
  const [status, setStatus] = useState('PENDING');
  const pollRef = useRef(null);

  useEffect(() => {
    if (!open || !pixData?.pledge_id) return undefined;
    setStatus('PENDING');

    pollRef.current = setInterval(async () => {
      try {
        const res = await pledgesAPI.getStatus(pixData.pledge_id);
        if (res.data?.status === 'PAID') {
          clearInterval(pollRef.current);
          setStatus('PAID');
          toast.success('Pagamento confirmado! Obrigado pelo apoio 💜');
          if (onPaid) onPaid();
        }
      } catch (err) {
        // mantém o polling; erros transitórios não devem interromper
      }
    }, 4000);

    return () => clearInterval(pollRef.current);
  }, [open, pixData, onPaid]);

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(pixData.pix_copia_e_cola || '');
      toast.success('Código PIX copiado!');
    } catch (err) {
      toast.error('Não foi possível copiar o código');
    }
  };

  if (!pixData) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md" data-testid="pix-dialog">
        <DialogHeader>
          <DialogTitle>Pague com PIX</DialogTitle>
        </DialogHeader>

        {status === 'PAID' ? (
          <div className="flex flex-col items-center py-8 space-y-3">
            <CheckCircle2 className="w-16 h-16 text-green-600 dark:text-green-300" />
            <p className="text-lg font-semibold">Pagamento confirmado!</p>
            <p className="text-gray-500 dark:text-gray-400 text-sm text-center">
              Obrigado por apoiar este projeto.
            </p>
            <Button onClick={() => onOpenChange(false)} className="w-full" data-testid="pix-close-btn">
              Fechar
            </Button>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-4 py-2">
            {pixData.pix_qr_code_base64 ? (
              <img
                src={`data:image/png;base64,${pixData.pix_qr_code_base64}`}
                alt="QR Code PIX"
                className="w-56 h-56 border rounded-md"
                data-testid="pix-qr"
              />
            ) : (
              <p className="text-sm text-gray-500 dark:text-gray-400 text-center">
                QR indisponível — use o código copia e cola abaixo.
              </p>
            )}

            <div className="w-full">
              <label className="text-xs text-gray-500 dark:text-gray-400">PIX copia e cola</label>
              <div className="flex gap-2 mt-1">
                <input
                  readOnly
                  value={pixData.pix_copia_e_cola || ''}
                  className="flex-1 border rounded px-2 py-1 text-xs bg-gray-50 dark:bg-gray-900 truncate"
                  data-testid="pix-code"
                />
                <Button variant="outline" size="icon" onClick={copyCode} data-testid="pix-copy-btn">
                  <Copy className="w-4 h-4" />
                </Button>
              </div>
            </div>

            <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
              <Loader2 className="w-4 h-4 animate-spin" />
              Aguardando confirmação do pagamento...
            </div>
            <p className="text-xs text-gray-400 text-center">
              Abra o app do seu banco, escaneie o QR ou cole o código. A confirmação é automática.
            </p>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

export default PixPaymentDialog;
