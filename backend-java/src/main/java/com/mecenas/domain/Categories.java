package com.mecenas.domain;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Catalogo de categorias culturais e tags (porte de models.CATEGORIES / CULTURAL_TAGS). */
public final class Categories {

    private Categories() {
    }

    public record CategoryInfo(String name, String icon,
                               Map<String, String> subcategories,
                               List<String> tiposProjeto) {
    }

    private static Map<String, String> sub(String... kv) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2) {
            m.put(kv[i], kv[i + 1]);
        }
        return Collections.unmodifiableMap(m);
    }

    public static final Map<String, CategoryInfo> CATEGORIES;

    static {
        Map<String, CategoryInfo> m = new LinkedHashMap<>();
        m.put("ARTES_VISUAIS", new CategoryInfo("Artes Visuais", "🎨",
                sub("pintura", "Pintura", "desenho", "Desenho", "escultura", "Escultura",
                        "gravura", "Gravura", "ilustracao", "Ilustração",
                        "fotografia_artistica", "Fotografia artística", "arte_digital", "Arte digital",
                        "arte_urbana", "Arte urbana / Grafite", "instalacao_artistica", "Instalação artística",
                        "outros", "Outros"),
                List.of("Produção de obra", "Exposição", "Série de obras", "Livro de arte",
                        "Galeria virtual", "Residência artística", "Intervenção urbana", "Outros")));
        m.put("ARTES_CENICAS", new CategoryInfo("Artes Cênicas", "🎭",
                sub("teatro", "Teatro", "danca", "Dança", "performance_artistica", "Performance artística",
                        "circo", "Circo", "teatro_musical", "Teatro musical", "opera", "Ópera",
                        "contacao_historias", "Contação de histórias", "outros", "Outros"),
                List.of("Montagem de espetáculo", "Turnê", "Festival", "Formação artística",
                        "Produção de cenário/figurino", "Temporada teatral", "Workshop/Oficina", "Outros")));
        m.put("MUSICA", new CategoryInfo("Música", "🎵",
                sub("mpb", "Música popular brasileira", "instrumental", "Música instrumental",
                        "erudita", "Música erudita", "coral", "Coral", "producao_musical", "Produção musical",
                        "composicao", "Composição", "rock_pop", "Rock / Pop", "sertanejo", "Sertanejo",
                        "forro_regional", "Forró / Regional", "rap_hiphop", "Rap / Hip-hop",
                        "eletronica", "Música eletrônica", "jazz_blues", "Jazz / Blues", "outros", "Outros"),
                List.of("Gravação de álbum", "Videoclipe", "Turnê musical", "Produção de single",
                        "Festival musical", "Show ao vivo", "Masterização/Mixagem", "Outros")));
        m.put("AUDIOVISUAL", new CategoryInfo("Audiovisual", "🎬",
                sub("cinema", "Cinema", "curta_metragem", "Curta-metragem", "documentario", "Documentário",
                        "animacao", "Animação", "webserie", "Websérie", "videoclipe", "Videoclipe",
                        "podcast", "Podcast", "videoarte", "Videoarte", "outros", "Outros"),
                List.of("Produção de filme", "Pós-produção", "Distribuição",
                        "Festival audiovisual", "Roteiro/Pré-produção", "Série documental", "Outros")));
        m.put("LITERATURA", new CategoryInfo("Literatura", "📚",
                sub("romance", "Romance", "conto", "Conto", "poesia", "Poesia", "cronica", "Crônica",
                        "literatura_infantil", "Literatura infantil", "hq_quadrinhos", "HQ / Quadrinhos",
                        "ensaios_culturais", "Ensaios culturais", "ficcao_cientifica", "Ficção científica",
                        "fantasia", "Fantasia", "biografia", "Biografia", "cordel", "Cordel", "outros", "Outros"),
                List.of("Publicação de livro", "Antologia", "Revista literária",
                        "Audiolivro", "E-book", "Sarau/Slam", "Clube do livro", "Outros")));
        m.put("ARTESANATO", new CategoryInfo("Artesanato e Arte Tradicional", "🏺",
                sub("ceramica", "Cerâmica", "madeira", "Madeira", "textil", "Têxtil", "bordado", "Bordado",
                        "arte_indigena", "Arte indígena", "arte_popular", "Arte popular brasileira",
                        "joalheria", "Joalheria artesanal", "couro", "Trabalho em couro",
                        "vidro", "Vidro artístico", "papel", "Papel artesanal", "outros", "Outros"),
                List.of("Coleção artesanal", "Oficina cultural", "Feira de artesanato",
                        "Preservação de técnicas tradicionais", "Cooperativa/Coletivo",
                        "Catálogo de produtos", "Outros")));
        m.put("ARTE_DIGITAL", new CategoryInfo("Arte Digital e Novas Mídias", "💻",
                sub("arte_digital_2d", "Arte digital 2D", "arte_digital_3d", "Arte digital 3D",
                        "game_art", "Game art", "arte_interativa", "Arte interativa",
                        "realidade_virtual", "Realidade virtual", "realidade_aumentada", "Realidade aumentada",
                        "motion_design", "Motion design", "arte_generativa", "Arte generativa/IA",
                        "nft_arte", "NFT / Crypto arte", "outros", "Outros"),
                List.of("Jogo independente", "Experiência interativa", "Exposição digital",
                        "Instalação tecnológica", "App/Plataforma artística", "Coleção digital", "Outros")));
        m.put("PATRIMONIO", new CategoryInfo("Patrimônio Cultural e Memória", "🏛️",
                sub("restauro_artistico", "Restauro artístico", "preservacao_historica", "Preservação histórica",
                        "museologia", "Museologia", "cultura_regional", "Cultura regional",
                        "memoria_oral", "Memória oral", "arqueologia", "Arqueologia",
                        "acervo_digital", "Acervo digital", "outros", "Outros"),
                List.of("Restauro de obra", "Exposição histórica", "Documentação cultural",
                        "Arquivo digital", "Inventário cultural", "Pesquisa histórica",
                        "Mapeamento cultural", "Outros")));
        CATEGORIES = Collections.unmodifiableMap(m);
    }

    public static final List<String> CULTURAL_TAGS = List.of(
            "Cultura indígena", "Cultura afro-brasileira", "Cultura quilombola", "Arte LGBTQIA+",
            "Arte feminina", "Arte periférica", "Arte inclusiva/Acessibilidade", "Arte cristã",
            "Arte de matriz africana", "Cultura nordestina", "Cultura amazônica", "Cultura gaúcha",
            "Cultura mineira", "Cultura carioca", "Cultura paulista", "Cultura pantaneira",
            "Cultura sertaneja", "Cultura litorânea", "Cultura do cerrado", "Arte contemporânea",
            "Arte clássica", "Arte moderna", "Arte experimental", "Arte urbana", "Arte naïf",
            "Arte conceitual", "Arte minimalista", "Arte abstrata", "Arte figurativa",
            "Arte sustentável", "Arte ambiental", "Arte social", "Arte política", "Arte terapêutica",
            "Arte sacra", "Arte erótica", "Arte infantil", "Arte para idosos", "Educação cultural",
            "Cultura popular", "Cultura de rua", "Cultura digital", "Cultura maker",
            "Cultura colaborativa", "Economia criativa", "Empreendedorismo cultural",
            "Para famílias", "Para jovens", "Para crianças", "Para escolas", "Para empresas",
            "Gratuito/Popular", "Carnaval", "Festa junina", "Folclore brasileiro",
            "Tradições religiosas", "Festas populares", "Projeto online", "Projeto presencial",
            "Projeto híbrido", "Itinerante", "Permanente");
}
