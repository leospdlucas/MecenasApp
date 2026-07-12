import React from 'react';
import { Link } from 'react-router-dom';

const S = ({ n, title, children }) => (
  <section className="space-y-2">
    <h2 className="text-lg font-semibold text-verde-800 dark:text-verde-100">{n}. {title}</h2>
    <div className="text-gray-700 dark:text-gray-200 leading-relaxed space-y-2">{children}</div>
  </section>
);

const TermsOfUse = () => (
  <div className="max-w-3xl mx-auto space-y-8 py-8" data-testid="terms-page">
    <div>
      <h1 className="text-3xl font-bold text-verde-800 dark:text-verde-100">Termos de uso</h1>
      <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">Versão 1.0 (pré-produção) — última atualização: julho de 2026</p>
    </div>

    <S n="1" title="O que é o Mecenas">
      <p>
        O Mecenas é uma plataforma de financiamento coletivo cultural: conectamos criadores
        (autores, músicos, artistas) a pessoas e organizações que querem apoiar seus projetos.
        Atuamos como intermediários — as obras, campanhas e recompensas são de responsabilidade
        dos criadores que as publicam.
      </p>
    </S>

    <S n="2" title="Apoiar não é investir">
      <p className="bg-ouro-100 dark:bg-ouro-950 border border-ouro-300 dark:border-ouro-800 rounded-lg p-4 text-ouro-950 dark:text-ouro-100">
        <strong>O apoio a uma campanha é uma doação, que pode incluir recompensas de natureza
        não financeira</strong> (como exemplares da obra, experiências ou agradecimentos).
        Apoiar um projeto <strong>não</strong> gera participação em lucros, royalties, juros ou
        qualquer expectativa de retorno financeiro. O Mecenas não é uma plataforma de
        crowdfunding de investimento e não realiza ofertas de valores mobiliários
        (Resolução CVM 88/2022).
      </p>
    </S>

    <S n="3" title="Contas e papéis">
      <p>
        Você pode se cadastrar como leitor, apoiador, autor ou parceiro. É necessário fornecer
        um e-mail válido e confirmá-lo. Você é responsável por manter sua senha em sigilo e
        pelas atividades realizadas na sua conta. Contas de autor que desejem receber recursos
        passam por verificação de identidade (KYC).
      </p>
    </S>

    <S n="4" title="Campanhas: tudo-ou-nada">
      <p>
        As campanhas seguem o modelo <strong>tudo-ou-nada</strong>: se a meta for atingida até o
        prazo, o valor arrecadado (descontada a taxa da plataforma) é repassado ao criador; se a
        meta não for atingida, <strong>todos os apoios são estornados automaticamente</strong>
        aos apoiadores pelo mesmo meio de pagamento utilizado.
      </p>
    </S>

    <S n="5" title="Pagamentos e taxas">
      <p>
        Os pagamentos são processados por parceiros especializados (Stripe para cartão, Asaas
        para PIX) — o Mecenas não armazena dados de cartão. Sobre o valor arrecadado em campanhas
        bem-sucedidas incide a taxa da plataforma vigente no momento da criação da campanha
        (atualmente 10% no plano gratuito), destinada à manutenção do serviço.
      </p>
    </S>

    <S n="6" title="Conteúdo e propriedade intelectual">
      <p>
        As obras publicadas pertencem aos seus criadores. Ao publicar, o criador declara ser
        titular dos direitos do conteúdo e autoriza o Mecenas a exibi-lo na plataforma para fins
        de divulgação da campanha. É proibido publicar conteúdo ilegal, plagiado, ofensivo ou que
        viole direitos de terceiros — nesses casos a plataforma pode remover o conteúdo e
        suspender a conta.
      </p>
    </S>

    <S n="7" title="Responsabilidades do criador">
      <p>
        O criador é responsável por cumprir o que prometeu na campanha, incluindo a entrega das
        recompensas descritas. O Mecenas não garante a execução dos projetos, mas mantém
        ferramentas de reputação, verificação e moderação para proteger a comunidade.
      </p>
    </S>

    <S n="8" title="Seus dados e sua conta">
      <p>
        Tratamos seus dados conforme a nossa <Link to="/privacidade" className="text-blue-800 dark:text-blue-200 underline">Política de Privacidade</Link> e
        a LGPD. Você pode exportar todos os seus dados ou excluir sua conta a qualquer momento na
        página <strong>Minha conta</strong>. Registros financeiros são retidos pelo prazo exigido
        por obrigações legais e fiscais, de forma anonimizada.
      </p>
    </S>

    <S n="9" title="Alterações destes termos">
      <p>
        Podemos atualizar estes termos para refletir mudanças na plataforma ou na legislação.
        Mudanças relevantes serão comunicadas por e-mail ou aviso na plataforma; o uso continuado
        após a comunicação vale como concordância.
      </p>
    </S>

    <S n="10" title="Contato">
      <p>
        Dúvidas sobre estes termos: <a href="mailto:mecenasapp@gmail.com" className="text-blue-800 dark:text-blue-200 underline">mecenasapp@gmail.com</a>.
      </p>
      <p className="text-sm text-gray-500 dark:text-gray-400">
        Este documento é uma versão de pré-produção e será revisado por assessoria jurídica antes
        do lançamento oficial da plataforma.
      </p>
    </S>
  </div>
);

export default TermsOfUse;
