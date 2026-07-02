package com.ometeotl.citas.controller;

import com.ometeotl.citas.model.Cita;
import com.ometeotl.citas.repository.CitaRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@RestController
@RequestMapping("/api/citas")
public class CitaController {

    @Autowired
    private CitaRepository citaRepository;

    // 1. CREATE: Agendar una nueva cita (Lo usará el bot cuando el cliente confirme)
    @PostMapping
    public Cita crearCita(@RequestBody Cita cita) {
        String nuevoFolio;
        do {
            // Generamos una cadena corta de 4 caracteres usando UUID
            String codigoCorto = UUID.randomUUID().toString().substring(0, 4).toUpperCase();
            nuevoFolio = "DENT-" + codigoCorto;
        } while (citaRepository.existsByFolio(nuevoFolio)); // El bucle se repite solo si existe

        cita.setFolio(nuevoFolio);
        return citaRepository.save(cita);
    }

    // 2. READ: Obtener todas las citas (Ideal para un panel de administración)
    @GetMapping
    public List<Cita> obtenerTodas() {
        return citaRepository.findAll();
    }
    // 2.2 READ INTELIGENTE: Horarios disponibles para Dent-Ar
    @GetMapping("/disponibles")
    public List<LocalTime> obtenerHorariosDisponibles(@RequestParam String fecha) {
        LocalDate fechaConsulta = LocalDate.parse(fecha);
        java.time.DayOfWeek diaSemana = fechaConsulta.getDayOfWeek();

        // 1. Establecer hora de cierre dinámica según el día de la semana
        LocalTime horaApertura = LocalTime.of(9, 0);
        LocalTime horaCierre;

        switch (diaSemana) {
            case SATURDAY -> horaCierre = LocalTime.of(18, 0); // Sábados de 9:00 a 18:00
            case SUNDAY -> horaCierre = LocalTime.of(15, 0);   // Domingos de 9:00 a 15:00
            default -> horaCierre = LocalTime.of(21, 0);       // Lunes a viernes de 9:00 a 21:00
        }

        // 2. Buscamos las citas de ese día que NO estén canceladas
        List<Cita> citasOcupadas = citaRepository.findByFechaAndEstadoNot(fechaConsulta, "CANCELADA");
        List<LocalTime> horasOcupadas = citasOcupadas.stream()
                .map(Cita::getHora)
                .toList();

        // 3. Generamos el horario laboral en bloques de 30 minutos
        List<LocalTime> horariosDisponibles = new ArrayList<>();
        LocalTime horaEvaluada = horaApertura;

        while (horaEvaluada.isBefore(horaCierre)) {
            // Si la hora evaluada no está en la lista de ocupadas, la agregamos
            if (!horasOcupadas.contains(horaEvaluada)) {
                horariosDisponibles.add(horaEvaluada);
            }
            // Avanzamos 30 minutos para el siguiente turno
            horaEvaluada = horaEvaluada.plusMinutes(30);
        }

        return horariosDisponibles;
    }

    // 2.1 READ ESPECIAL: Consultar qué horarios están ocupados hoy (Para el Bot)
    @GetMapping("/ocupadas")
    public List<Cita> obtenerCitasOcupadas(@RequestParam String fecha) {
        LocalDate fechaConsulta = LocalDate.parse(fecha);
        // Traemos todas las citas de ese día que NO estén canceladas
        return citaRepository.findByFechaAndEstadoNot(fechaConsulta, "CANCELADA");
    }

    // 3. UPDATE: Actualizar estado o datos de la cita (Ej. Cambiar a "CONFIRMADA" o "CANCELADA")
    @PutMapping("/{id}")
    public ResponseEntity<Cita> actualizarCita(@PathVariable Long id, @RequestBody Cita detallesCita) {
        Optional<Cita> citaExistente = citaRepository.findById(id);

        if (citaExistente.isPresent()) {
            Cita cita = citaExistente.get();
            cita.setTelefonoCliente(detallesCita.getTelefonoCliente());
            cita.setFecha(detallesCita.getFecha());
            cita.setHora(detallesCita.getHora());
            cita.setEstado(detallesCita.getEstado());
            return ResponseEntity.ok(citaRepository.save(cita));
        }
        return ResponseEntity.notFound().build();
    }

    // 4. DELETE: Eliminar una cita de la base de datos definitivamente
    @DeleteMapping("/{id}")
    public ResponseEntity<Void> eliminarCita(@PathVariable Long id) {
        if (citaRepository.existsById(id)) {
            citaRepository.deleteById(id);
            return ResponseEntity.ok().build();
        }
        return ResponseEntity.notFound().build();
    }
}