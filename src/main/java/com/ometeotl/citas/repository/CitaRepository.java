package com.ometeotl.citas.repository;

import com.ometeotl.citas.model.Cita;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;

@Repository
public interface CitaRepository extends JpaRepository<Cita, Long> {
    // Spring Boot detecta el nombre del método y crea la consulta SQL automáticamente
    // Esto lo usaremos para decirle al bot qué citas ya están ocupadas en un día específico
    List<Cita> findByFechaAndEstadoNot(LocalDate fecha, String estado);
    // Spring Boot escribirá el SQL por nosotros
    boolean existsByFolio(String folio);
}
