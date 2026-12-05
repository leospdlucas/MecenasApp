package com.mecenas.config;

import java.util.Map;

/**
 * Capas das obras de demonstração: fotos reais da Wikimedia Commons, escolhidas
 * uma a uma pelo tema de cada campanha, todas com licença livre (domínio público,
 * CC0, CC BY ou CC BY-SA). CC BY/BY-SA exigem atribuição — por isso o crédito
 * é gravado junto e exibido na página da obra.
 */
final class DemoCovers {

    private DemoCovers() {
    }

    record Cover(String url, String credit, String pageUrl) {
    }

    static final Map<String, Cover> BY_TITLE = Map.ofEntries(
            Map.entry("A Costureira de Palavras", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/76/Crafts_made_of_yo-yo.jpg/960px-Crafts_made_of_yo-yo.jpg",
                    "Foto: Vintage Fairytale* · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Crafts_made_of_yo-yo.jpg")),
            Map.entry("Acervo do Rádio Velho", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6e/Late_1960s_Grundig_TK_145_de_luxe_reel_to_reel_tape_recorder_Furth_Bavaria_West_Germany.jpg/960px-Late_1960s_Grundig_TK_145_de_luxe_reel_to_reel_tape_recorder_Furth_Bavaria_West_Germany.jpg",
                    "Foto: R. Henrik Nilsson · CC BY 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Late_1960s_Grundig_TK_145_de_luxe_reel_to_reel_tape_recorder_Furth_Bavaria_West_Germany.jpg")),
            Map.entry("Auto da Rua Nova", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Grupo_Galp%C3%A3o_Caetit%C3%A9_Gigantes_da_Montanha_3.png/960px-Grupo_Galp%C3%A3o_Caetit%C3%A9_Gigantes_da_Montanha_3.png",
                    "Foto: André Koehne and Fábio Alves (Direcom-PMC) · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Grupo_Galp%C3%A3o_Caetit%C3%A9_Gigantes_da_Montanha_3.png")),
            Map.entry("Barro e Luz", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/18/Diwali_Oil_lamps_Darjeeling.jpg/960px-Diwali_Oil_lamps_Darjeeling.jpg",
                    "Foto: Benoy · CC BY-SA 3.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Diwali_Oil_lamps_Darjeeling.jpg")),
            Map.entry("Barro que Canta", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/47/Artesanato_em_barro_20250526_100448.jpg/960px-Artesanato_em_barro_20250526_100448.jpg",
                    "Foto: Heinrart · CC BY 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Artesanato_em_barro_20250526_100448.jpg")),
            Map.entry("Beco das Sete Portas", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/96/Corti%C3%A7o.jpg/960px-Corti%C3%A7o.jpg",
                    "Foto: Naíra Teixeira Dias from São Paulo, Brasil · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Cortiço.jpg")),
            Map.entry("Bichos do Sertão", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/06/Bumba_Boi_Maranhao.jpg/960px-Bumba_Boi_Maranhao.jpg",
                    "Foto: Mauricioalexandre55 · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Bumba_Boi_Maranhao.jpg")),
            Map.entry("Cadernos do Recôncavo", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8f/Centro_Hist%C3%B3rico_de_Cachoeira_Bahia_Rua_Benjamin_Constant_2019-9315.jpg/960px-Centro_Hist%C3%B3rico_de_Cachoeira_Bahia_Rua_Benjamin_Constant_2019-9315.jpg",
                    "Foto: Paul R. Burley · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Centro_Hist%C3%B3rico_de_Cachoeira_Bahia_Rua_Benjamin_Constant_2019-9315.jpg")),
            Map.entry("Carnaval em RV", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/04/Para%C3%ADdo_do_Tuiuti_2013_bateria.jpg/960px-Para%C3%ADdo_do_Tuiuti_2013_bateria.jpg",
                    "Foto: Circuito Fora do Eixo · CC BY-SA 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Para%C3%ADdo_do_Tuiuti_2013_bateria.jpg")),
            Map.entry("Cartas Animadas", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/87/Carta%2C_Museu_do_Colono_%282022-361%29.jpg/960px-Carta%2C_Museu_do_Colono_%282022-361%29.jpg",
                    "Foto: Autor desconhecido · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Carta,_Museu_do_Colono_(2022-361).jpg")),
            Map.entry("Casarão da Estação", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/73/Antiga_esta%C3%A7%C3%A3o_ferrovi%C3%A1ria_de_Sousa_%28PB%29.jpg/960px-Antiga_esta%C3%A7%C3%A3o_ferrovi%C3%A1ria_de_Sousa_%28PB%29.jpg",
                    "Foto: Marcos Elias de Oliveira Júnior · CC0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Antiga_esta%C3%A7%C3%A3o_ferrovi%C3%A1ria_de_Sousa_(PB).jpg")),
            Map.entry("Circo de Retalhos", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9b/Zanni_Circus_%2840815154631%29.jpg/960px-Zanni_Circus_%2840815154631%29.jpg",
                    "Foto: Carlos Ebert from São Paulo, Brazil · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Zanni_Circus_(40815154631).jpg")),
            Map.entry("Contos da Várzea", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4b/Literatura_de_Cordel_%2834791010662%29.jpg/960px-Literatura_de_Cordel_%2834791010662%29.jpg",
                    "Foto: Emerson Pardo · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Literatura_de_Cordel_(34791010662).jpg")),
            Map.entry("Coral das Marés", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/af/Anna_Crusis_Womens_Choir_2014-12-07_DSCF0913_Crop.jpg/960px-Anna_Crusis_Womens_Choir_2014-12-07_DSCF0913_Crop.jpg",
                    "Foto: Mary Mark Ockerbloom · CC0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Anna_Crusis_Womens_Choir_2014-12-07_DSCF0913_Crop.jpg")),
            Map.entry("Cordel Eletrônico", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/59/Mestre_bulebule_minc_flickr.jpg/960px-Mestre_bulebule_minc_flickr.jpg",
                    "Foto: Janine Moraes/Ministério da Cultura(Brasil)/flickr · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Mestre_bulebule_minc_flickr.jpg")),
            Map.entry("Cores da Quebrada", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f8/Arte_urbana_no_Centro_de_S%C3%A3o_Paulo.jpg/960px-Arte_urbana_no_Centro_de_S%C3%A3o_Paulo.jpg",
                    "Foto: Guilherme B Alves · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Arte_urbana_no_Centro_de_S%C3%A3o_Paulo.jpg")),
            Map.entry("Cortejo das Águas", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/90/Caboclo_de_Lan%C3%A7a_do_Maracatu_Rural.jpg/960px-Caboclo_de_Lan%C3%A7a_do_Maracatu_Rural.jpg",
                    "Foto: Hansfotos · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Caboclo_de_Lan%C3%A7a_do_Maracatu_Rural.jpg")),
            Map.entry("Couro & Cantiga", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/14/Tools_used_by_Brazil%27s_Nordest_Cowboys_and_Vaquejada.jpg/960px-Tools_used_by_Brazil%27s_Nordest_Cowboys_and_Vaquejada.jpg",
                    "Foto: Wilfredo Rodríguez (Wilfredor) · CC0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Tools_used_by_Brazil%27s_Nordest_Cowboys_and_Vaquejada.jpg")),
            Map.entry("Fios da Terra", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/Fiandeiras_do_Projeto_Veredas_%2816213838036%29.jpg/960px-Fiandeiras_do_Projeto_Veredas_%2816213838036%29.jpg",
                    "Foto: Davi Mello · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Fiandeiras_do_Projeto_Veredas_(16213838036).jpg")),
            Map.entry("Floresta Generativa", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/67/Detalhe_do_reflorestamento.JPG/960px-Detalhe_do_reflorestamento.JPG",
                    "Foto: Silvia do valle · CC BY-SA 3.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Detalhe_do_reflorestamento.JPG")),
            Map.entry("Ladrilhos de Ontem", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c0/At_Santos%2C_Brazil_2017_140.jpg/960px-At_Santos%2C_Brazil_2017_140.jpg",
                    "Foto: Photograph by Mike Peel (www.mikepeel.net). · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:At_Santos,_Brazil_2017_140.jpg")),
            Map.entry("Madeira de Lei", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/95/Man%C3%A9_gostoso_%2832639269807%29.jpg/960px-Man%C3%A9_gostoso_%2832639269807%29.jpg",
                    "Foto: Ministério Público de Pernambuco · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Man%C3%A9_gostoso_(32639269807).jpg")),
            Map.entry("Maré Viva", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b0/A-chegada-de-jangada.jpg/960px-A-chegada-de-jangada.jpg",
                    "Foto: Kady2001 · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:A-chegada-de-jangada.jpg")),
            Map.entry("Memória das Benzedeiras", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/89/Amanhecer_-_Vale_do_Jequitinhonha.jpg/960px-Amanhecer_-_Vale_do_Jequitinhonha.jpg",
                    "Foto: AndréOlmos · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Amanhecer_-_Vale_do_Jequitinhonha.jpg")),
            Map.entry("Moringa", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/08/Boneco_de_barro_%2833704819968%29.jpg/960px-Boneco_de_barro_%2833704819968%29.jpg",
                    "Foto: Ministério Público de Pernambuco · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Boneco_de_barro_(33704819968).jpg")),
            Map.entry("Museu de Bolso", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/87/Museu_do_Folclore_de_S%C3%A3o_Jos%C3%A9_dos_Campos_14.jpg/960px-Museu_do_Folclore_de_S%C3%A3o_Jos%C3%A9_dos_Campos_14.jpg",
                    "Foto: Sofia de Almeida Sampaio · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Museu_do_Folclore_de_S%C3%A3o_Jos%C3%A9_dos_Campos_14.jpg")),
            Map.entry("Prosa de Feira", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/35/Feira_livre_%2847528859712%29.jpg/960px-Feira_livre_%2847528859712%29.jpg",
                    "Foto: Ministério Público de Pernambuco · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Feira_livre_(47528859712).jpg")),
            Map.entry("Rendas do Litoral", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/93/Mulher_trabalhando_na_produ%C3%A7%C3%A3o_de_renda_de_bilros.JPG/960px-Mulher_trabalhando_na_produ%C3%A7%C3%A3o_de_renda_de_bilros.JPG",
                    "Foto: Luiznazareno · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Mulher_trabalhando_na_produ%C3%A7%C3%A3o_de_renda_de_bilros.JPG")),
            Map.entry("Retratos do Cais", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/58/Dockworker%2C_San_Francisco_%2817041360387%29.jpg/960px-Dockworker%2C_San_Francisco_%2817041360387%29.jpg",
                    "Foto: PiConsti · CC BY-SA 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Dockworker,_San_Francisco_(17041360387).jpg")),
            Map.entry("Rota dos Quilombos", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cd/Quilombo_do_Kaonge_-_Cachoeira%2C_Bahia_13.jpg/960px-Quilombo_do_Kaonge_-_Cachoeira%2C_Bahia_13.jpg",
                    "Foto: SouDiana · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Quilombo_do_Kaonge_-_Cachoeira,_Bahia_13.jpg")),
            Map.entry("Sarau na Praça", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8e/Contato_Liter%C3%A1rio_-_Sarau_de_Saraus_%289725726221%29.jpg/960px-Contato_Liter%C3%A1rio_-_Sarau_de_Saraus_%289725726221%29.jpg",
                    "Foto: Festival Contato · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Contato_Liter%C3%A1rio_-_Sarau_de_Saraus_(9725726221).jpg")),
            Map.entry("Serrote & Cia.", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/04/Bienal_de_Quadrinhos_de_Curitiba_2023_-_Exposi%C3%A7%C3%A3o_Lilian_Mitsunaga_2.jpg/960px-Bienal_de_Quadrinhos_de_Curitiba_2023_-_Exposi%C3%A7%C3%A3o_Lilian_Mitsunaga_2.jpg",
                    "Foto: Lucio Luiz · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Bienal_de_Quadrinhos_de_Curitiba_2023_-_Exposi%C3%A7%C3%A3o_Lilian_Mitsunaga_2.jpg")),
            Map.entry("Sertão Pixelado", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Pedra_do_Ing%C3%A1_PB_BR.jpg/960px-Pedra_do_Ing%C3%A1_PB_BR.jpg",
                    "Foto: Rogerio121402 · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Pedra_do_Ing%C3%A1_PB_BR.jpg")),
            Map.entry("Sinfonia do Sertão", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ee/Banda_de_P%C3%ADfanos_do_Mestre_Raimundo_Aniceto.jpg/960px-Banda_de_P%C3%ADfanos_do_Mestre_Raimundo_Aniceto.jpg",
                    "Foto: Ribaneto · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Banda_de_Pífanos_do_Mestre_Raimundo_Aniceto.jpg")),
            Map.entry("Vinil da Quebrada", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f2/2010-04-25_Scratching_%28turntablism%29.jpg/960px-2010-04-25_Scratching_%28turntablism%29.jpg",
                    "Foto: 黃 zero · CC BY-SA 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:2010-04-25_Scratching_(turntablism).jpg")),
            Map.entry("Viola de Dez Cordas", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f9/Tangedor_de_viola_%28Diamantina%29_-_foto_Paulo_Castagna.jpg/960px-Tangedor_de_viola_%28Diamantina%29_-_foto_Paulo_Castagna.jpg",
                    "Foto: Paulo Castagna · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Tangedor_de_viola_(Diamantina)_-_foto_Paulo_Castagna.jpg")),
            Map.entry("Vozes do Sertão", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f5/Reisado_cearense_-_6456_029.jpg/960px-Reisado_cearense_-_6456_029.jpg",
                    "Foto: Maria Eugenia Tita · CC BY 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Reisado_cearense_-_6456_029.jpg")),
            Map.entry("Vozes que Contam", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/75/Cuentacuentos.jpg/960px-Cuentacuentos.jpg",
                    "Foto: MaraFergo · CC BY-SA 4.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Cuentacuentos.jpg")),
            Map.entry("Xilogravuras do Agreste", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/eb/NadimMaluf_GraficaLiraNordestina_JuazeiroDoNorte_CE_%2840935783922%29.jpg/960px-NadimMaluf_GraficaLiraNordestina_JuazeiroDoNorte_CE_%2840935783922%29.jpg",
                    "Foto: MTur Destinos · Public domain · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:NadimMaluf_GraficaLiraNordestina_JuazeiroDoNorte_CE_(40935783922).jpg")),
            Map.entry("Ópera do Mangue", new Cover(
                    "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ef/Mangue_Beat_da_Barra_Grande_%284339705456%29.jpg/960px-Mangue_Beat_da_Barra_Grande_%284339705456%29.jpg",
                    "Foto: Otávio Nogueira from Fortaleza, BR · CC BY 2.0 · Wikimedia Commons",
                    "https://commons.wikimedia.org/wiki/File:Mangue_Beat_da_Barra_Grande_(4339705456).jpg")));
}
