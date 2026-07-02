package com.ometeotl.citas.model;

import jakarta.persistence.*;
import java.time.LocalDate;
import java.time.LocalTime;

@Entity
@Table(name = "citas")
public class Cita {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String telefonoCliente;

    @Column(nullable = false)
    private LocalDate fecha;

    @Column(nullable = false)
    private LocalTime hora;

    // Puede ser: "PENDIENTE", "CONFIRMADA", "CANCELADA"
    @Column(nullable = false)
    private String estado = "PENDIENTE";

    @Column(nullable = false, unique = true, length = 10)
    private String folio;

    // Constructores vacíos y con parámetros (JPA los necesita)
    public Cita() {}

    public Cita(String telefonoCliente, LocalDate fecha, LocalTime hora) {
        this.telefonoCliente = telefonoCliente;
        this.fecha = fecha;
        this.hora = hora;
    }

    // Getters y Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getTelefonoCliente() { return telefonoCliente; }
    public void setTelefonoCliente(String telefonoCliente) { this.telefonoCliente = telefonoCliente; }

    public LocalDate getFecha() { return fecha; }
    public void setFecha(LocalDate fecha) { this.fecha = fecha; }

    public LocalTime getHora() { return hora; }
    public void setHora(LocalTime hora) { this.hora = hora; }

    public String getEstado() { return estado; }
    public void setEstado(String estado) { this.estado = estado; }

    public String getFolio() { return folio; }
    public void setFolio(String folio) { this.folio = folio; }
}