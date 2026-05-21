package br.com.omni.rodas.usecase.veiculo.decodificacao;

import br.com.omni.cox.starter.exception.CoxHttpClientException;
import br.com.omni.cox.starter.http.cliente.DecodificadorPlacaVinWS;
import br.com.omni.cox.starter.http.domain.response.DecodificadorResponse;
import br.com.omni.rodas.domain.vo.v2.DecodificacaoVO;
import br.com.omni.rodas.domain.vo.v2.RegistrarConsultaDecodificacaoInputVO;
import br.com.omni.rodas.exception.BusinessRuleException;
import br.com.omni.rodas.gateway.database.oracle.entity.ConsultasDecodificacao;
import br.com.omni.rodas.gateway.database.oracle.repository.ConsultasDecodificacaoRepositoryFacade;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.StringUtils;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;

import java.util.*;

@Slf4j
@Component
@RequiredArgsConstructor
public class ConsultarDecodificacao {

    private static final String MSG_FALHA_COX = "Falha ao consultar servico de decodificacao de placa. Tente novamente mais tarde.";
    private static final String ORIGEM_COX = "COX";
    private static final String MSG_PLACA_INVALIDA = "Placa inválida para decodificação.";

    private final ObjectMapper objectMapper;
    private final DecodificadorPlacaVinWS decodificadorPlacaVinWS;
    private final RegistrarConsultaDecodificacao registrarConsultaDecodificacao;
    private final ConsultasDecodificacaoRepositoryFacade consultasDecodificacaoRepositoryFacade;

    public List<DecodificacaoVO> executar(String placa) {
        String placaNormalizada = normalizarPlaca(placa);

        if (StringUtils.isBlank(placaNormalizada)) {
            throw BusinessRuleException.newRegraNegocioException("FAIL", MSG_PLACA_INVALIDA);
        }

        try {
            Optional<ConsultasDecodificacao> consultaDecodificada =
                consultasDecodificacaoRepositoryFacade.buscaUltimaPlacaValida(placaNormalizada);

            if (consultaDecodificada.isPresent()) {
                return List.of(mapearRespostaDoCache(consultaDecodificada.get()));
            }

            DecodificadorResponse response = chamarCoxComRetry(placaNormalizada);

            if (response == null || response.decoder() == null || StringUtils.isBlank(response.decoder().molicarId())) {
                registrarAuditoria(placaNormalizada, extrairUf(response), response, HttpStatus.NO_CONTENT.value());
                return Collections.emptyList();
            }

            registrarAuditoria(placaNormalizada, extrairUf(response), response, HttpStatus.OK.value());
            return List.of(mapearResposta(response));

        } catch (BusinessRuleException ex) {
            throw ex;
        } catch (CoxHttpClientException ex) {
            int statusCode = ex.getStatusCode();
            int statusCodeAuditoria = statusCode > 0 ? statusCode : HttpStatus.BAD_GATEWAY.value();
            if (statusCode == 400 || statusCode == 404) {
                log.warn("Placa nao encontrada/invalida no COX: {}. Status: {}", placaNormalizada, statusCode);
                registrarAuditoria(placaNormalizada, null, null, statusCodeAuditoria);
                return Collections.emptyList();
            }
            log.error("Erro ao consultar COX para placa {}. Status code: {}", placaNormalizada, statusCode, ex);
            registrarAuditoria(placaNormalizada, null, null, statusCodeAuditoria);
            throw BusinessRuleException.builder()
                .httpStatus(HttpStatus.BAD_GATEWAY)
                .message(MSG_FALHA_COX)
                .build();
        } catch (Exception ex) {
            log.error("Erro ao consultar COX para placa {}.", placaNormalizada, ex);
            registrarAuditoria(placaNormalizada, null, null, HttpStatus.BAD_GATEWAY.value());
            throw BusinessRuleException.builder()
                .httpStatus(HttpStatus.BAD_GATEWAY)
                .message(MSG_FALHA_COX)
                .build();
        }
    }

    private DecodificadorResponse chamarCoxComRetry(String placa) {
        try {
            return decodificadorPlacaVinWS.decodificarPlaca(placa);
        } catch (CoxHttpClientException ex) {
            int status = ex.getStatusCode();
            if (status >= 400 && status < 500) {
                throw ex;
            }
            int statusAuditoria = status > 0 ? status : HttpStatus.BAD_GATEWAY.value();
            log.warn("COX retornou {} para placa {}. Retentando...", statusAuditoria, placa);
            registrarAuditoria(placa, null, null, statusAuditoria);
        }

        return decodificadorPlacaVinWS.decodificarPlaca(placa);
    }

    private String extrairUf(DecodificadorResponse response) {
        if (response == null || response.vehicleData() == null) {
            return null;
        }
        return response.vehicleData().ufCurrent();
    }

    private DecodificacaoVO mapearRespostaDoCache(ConsultasDecodificacao consultasDecodificacao) {
        try {
            DecodificadorResponse response = objectMapper.readValue(
                consultasDecodificacao.getPayloadResponse(),
                DecodificadorResponse.class
            );
            return mapearResposta(response);
        } catch (Exception ex) {
            log.error("Erro ao desserializar payloadResponse para placa {}", consultasDecodificacao.getPlaca(), ex);
            throw BusinessRuleException.builder()
                .httpStatus(HttpStatus.INTERNAL_SERVER_ERROR)
                .message(MSG_FALHA_COX)
                .build();
        }
    }

    private DecodificacaoVO mapearResposta(DecodificadorResponse response) {
        DecodificadorResponse.Decoder decoder = response.decoder();
        DecodificadorResponse.VehicleData vehicleData = response.vehicleData();

        DecodificacaoVO.DecodificacaoVOBuilder builder = DecodificacaoVO.builder()
            .placa(decoder.plate())
            .vin(decoder.vin())
            .idMolicar(decoder.molicarId())
            .statusCox(decoder.status() != null ? decoder.status().toString() : null)
            .anoModelo(decoder.modelYear());

        if (vehicleData != null) {
            builder
                .anoFabricacao(vehicleData.manufacturedYear())
                .ufOrigem(vehicleData.ufOrigin())
                .ufAtual(vehicleData.ufCurrent())
                .marca(vehicleData.brand())
                .modelo(vehicleData.model())
                .versao(vehicleData.version())
                .tipoVeiculo(vehicleData.vehicleType())
                .especieVeiculo(vehicleData.vehicleSpecie())
                .corVeiculo(vehicleData.vehicleColor())
                .tipoCombustivel(vehicleData.fuelType());
        }

        return builder.build();
    }

    private String normalizarPlaca(String placa) {
        if (StringUtils.isBlank(placa)) {
            return "";
        }
        return placa.replaceAll("[^A-Za-z0-9]", "").toUpperCase(Locale.ROOT);
    }

    private void registrarAuditoria(String placa, String estado, DecodificadorResponse response, int statusCode) {

        RegistrarConsultaDecodificacaoInputVO input = RegistrarConsultaDecodificacaoInputVO.builder()
            .placa(placa)
            .estado(estado)
            .origem(ORIGEM_COX)
            .requestSnapshot(Map.of("placa", placa))
            .payloadResponse(response)
            .statusCode(statusCode)
            .build();

        try {
            registrarConsultaDecodificacao.executar(input);
        } catch (Exception ex) {
            log.error("Falha ao registrar auditoria de consulta COX para placa {} estado {}", placa, estado, ex);
        }
    }
}
