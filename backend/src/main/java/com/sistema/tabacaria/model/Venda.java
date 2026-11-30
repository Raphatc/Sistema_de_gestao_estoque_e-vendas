package com.sistema.tabacaria.model;

import jakarta.persistence.*;
import lombok.Data;
import java.time.LocalDate;
import com.fasterxml.jackson.annotation.JsonIgnore;

@Data
@Entity
@Table(name = "vendas")
public class Venda {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String marca;
    private String sabor;
    private Double faturamento;
    private Double lucro;
    /** Efeito real deste recebimento na dívida; null identifica registros antigos sem essa informação. */
    @JsonIgnore
    @Column(name = "divida_abatida")
    private Double dividaAbatida;
    private LocalDate dataVenda;

    private String statusPagamento = "PAGO"; // "PAGO" ou "A_PRAZO"

    /** Data combinada para o cliente pagar (só faz sentido em A_PRAZO). */
    private LocalDate dataVencimento;
}
