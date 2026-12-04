package com.mecenas;

import static org.assertj.core.api.Assertions.assertThat;

import com.mecenas.common.TextSearch;
import com.mecenas.common.TextSearch.Field;
import java.util.List;
import org.junit.jupiter.api.Test;

class TextSearchTests {

    private static int score(String q, String titulo, String descricao) {
        return TextSearch.score(TextSearch.tokens(q), TextSearch.normalize(q),
                new Field(TextSearch.normalize(titulo), 5), new Field(TextSearch.normalize(descricao), 1));
    }

    @Test
    void ignoraAcentosEMaiusculas() {
        assertThat(TextSearch.normalize("Sertão PIXELADO!")).isEqualTo("sertao pixelado");
        assertThat(score("sertao", "Vozes do Sertão", "")).isPositive();
        assertThat(score("SERTÃO", "vozes do sertao", "")).isPositive();
    }

    @Test
    void exigeTodosOsTermos() {
        assertThat(score("sertao jogo", "Sertão Pixelado", "um jogo de plataforma")).isPositive();
        assertThat(score("sertao teatro", "Sertão Pixelado", "um jogo de plataforma")).isZero();
    }

    @Test
    void pluralCasaComSingular() {
        assertThat(TextSearch.tokens("livros cordel")).containsExactly("livro", "cordel");
        assertThat(score("livros", "Um livro de poesia", "")).isPositive();
    }

    @Test
    void tituloValeMaisQueDescricao() {
        assertThat(score("cordel", "Cordel Eletrônico", "")).isGreaterThan(score("cordel", "Álbum", "inspirado no cordel"));
    }

    @Test
    void consultaVaziaNaoCasa() {
        assertThat(TextSearch.tokens("  ")).isEqualTo(List.of());
        assertThat(score("", "qualquer", "")).isZero();
    }
}
