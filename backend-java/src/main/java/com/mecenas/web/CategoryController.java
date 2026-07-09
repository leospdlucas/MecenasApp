package com.mecenas.web;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Categories;
import com.mecenas.domain.CategoryType;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class CategoryController {

    @GetMapping("/categories")
    public Map<String, Object> listCategories() {
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("categories", Categories.CATEGORIES);
        response.put("category_types", Arrays.stream(CategoryType.values()).map(Enum::name).toList());
        response.put("classificacao_cultural", List.of(
                Map.of("id", "FORMACAO", "name", "Formação artística", "icon", "🎓"),
                Map.of("id", "PRODUCAO", "name", "Produção artística", "icon", "🎭"),
                Map.of("id", "PRESERVACAO", "name", "Preservação cultural", "icon", "🏛️"),
                Map.of("id", "DIFUSAO", "name", "Difusão cultural", "icon", "🌎")));
        response.put("tags", Categories.CULTURAL_TAGS);
        return response;
    }

    @GetMapping("/categories/{categoryType}/subcategories")
    public Map<String, Object> listSubcategories(@PathVariable String categoryType) {
        String key = categoryType.toUpperCase();
        Categories.CategoryInfo cat = Categories.CATEGORIES.get(key);
        if (cat == null) {
            throw ApiException.notFound("Categoria não encontrada");
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("category", key);
        response.put("name", cat.name());
        response.put("icon", cat.icon());
        response.put("subcategories", cat.subcategories());
        response.put("tipos_projeto", cat.tiposProjeto());
        return response;
    }

    @GetMapping("/tags")
    public Map<String, Object> listTags() {
        return Map.of("tags", Categories.CULTURAL_TAGS, "total", Categories.CULTURAL_TAGS.size());
    }
}
