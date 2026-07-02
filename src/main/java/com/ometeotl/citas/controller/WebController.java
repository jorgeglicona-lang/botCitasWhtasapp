package com.ometeotl.citas.controller;

import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;

@Controller
public class WebController {

    // Cuando alguien entre a la raíz de la página (http://localhost:8080/)
    @GetMapping("/")
    public String mostrarInicio() {
        // Spring Boot irá automáticamente a la carpeta 'static' a buscar este archivo
        return "index.html";
    }
}