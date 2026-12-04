package com.mecenas.service;

import com.mecenas.common.TextSearch;
import com.mecenas.domain.Categories;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import java.util.List;
import java.util.Objects;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** Relevância de uma obra para a busca — pesos únicos para a vitrine e para /search. */
final class WorkSearch {

    private WorkSearch() {
    }

    /** 0 = não casa. Título 5, tags/artista 3, categoria/subcategoria (rótulos) 2, descrição 1. */
    static int score(Work work, User author, List<String> tokens, String normalizedQuery) {
        Categories.CategoryInfo info = Categories.CATEGORIES.get(work.categoria);
        String categoria = Stream.of(
                        info == null ? null : info.name(),
                        info == null || work.subcategoria == null ? null : info.subcategories().get(work.subcategoria),
                        work.subcategoria == null ? null : work.subcategoria.replace('_', ' '))
                .filter(Objects::nonNull).collect(Collectors.joining(" "));
        return TextSearch.score(tokens, normalizedQuery,
                new TextSearch.Field(TextSearch.normalize(work.titulo), 5),
                new TextSearch.Field(TextSearch.normalize(
                        work.tags == null ? null : String.join(" ", work.tags)), 3),
                new TextSearch.Field(TextSearch.normalize(author == null ? null : author.name), 3),
                new TextSearch.Field(TextSearch.normalize(categoria), 2),
                new TextSearch.Field(TextSearch.normalize(work.descricao), 1));
    }
}
