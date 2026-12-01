import argparse
from datetime import datetime
from decimal import Decimal
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from models import Abastecimento, Alocacao, Motorista, Veiculo

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL não configurada no arquivo .env")

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def cmd_resumo() -> None:
    with SessionLocal() as session:
        stmt = (
            select(
                Veiculo.id_veiculo,
                Veiculo.placa,
                Veiculo.marca,
                Veiculo.modelo,
                Veiculo.quilometragem,
                Veiculo.status,
                func.count(Abastecimento.id_abastecimento).label("qtd_abast"),
                func.coalesce(func.sum(Abastecimento.valor_total), 0).label("total_gasto"),
            )
            .outerjoin(Abastecimento, Abastecimento.id_veiculo == Veiculo.id_veiculo)
            .group_by(Veiculo.id_veiculo)
            .order_by(Veiculo.id_veiculo)
        )
        rows = session.execute(stmt).all()
        print("ID | Placa    | Veículo            | KM     | Status        | Abast. | Gasto (R$)")
        print("-" * 86)
        for r in rows:
            veic = f"{r.marca} {r.modelo}"
            print(
                f"{r.id_veiculo:<2} | {r.placa:<8} | {veic:<18} | {r.quilometragem:<6} | "
                f"{r.status:<13} | {r.qtd_abast:<6} | {Decimal(r.total_gasto):.2f}"
            )


def cmd_registrar_abastecimento(
    id_veiculo: int,
    id_motorista: int,
    km_atual: int,
    litros: Decimal,
    valor_total: Decimal,
    tipo_combustivel: str,
    observacao: str | None,
    simular_erro: bool,
) -> None:
    with SessionLocal() as session:
        try:
            with session.begin():
                veiculo = session.get(Veiculo, id_veiculo)
                if not veiculo:
                    raise ValueError(f"Veículo {id_veiculo} não encontrado.")

                motorista = session.get(Motorista, id_motorista)
                if not motorista:
                    raise ValueError(f"Motorista {id_motorista} não encontrado.")

                if km_atual < veiculo.quilometragem:
                    raise ValueError(
                        f"KM informado ({km_atual}) é menor que a KM atual do veículo ({veiculo.quilometragem})."
                    )

                abast = Abastecimento(
                    id_veiculo=id_veiculo,
                    id_motorista=id_motorista,
                    data=datetime.now(),
                    km_atual=km_atual,
                    litros=litros,
                    valor_total=valor_total,
                    tipo_combustivel=tipo_combustivel,
                    observacao=observacao,
                )
                session.add(abast)
                veiculo.quilometragem = km_atual

                if simular_erro:
                    raise RuntimeError("Erro simulado antes do commit — testando ROLLBACK!")

            print(
                f"[COMMIT OK] Abastecimento #{abast.id_abastecimento} registrado; "
                f"veículo {veiculo.placa} agora está com {veiculo.quilometragem} km."
            )
        except (ValueError, RuntimeError, SQLAlchemyError) as exc:
            print(f"[ROLLBACK] Transação desfeita. Motivo: {exc}")


def cmd_registrar_alocacao(
    id_veiculo: int,
    id_motorista: int,
    km_saida: int,
    km_retorno: int,
    finalidade: str | None,
    novo_status: str,
) -> None:
    with SessionLocal() as session:
        try:
            with session.begin():
                veiculo = session.get(Veiculo, id_veiculo)
                if not veiculo:
                    raise ValueError(f"Veículo {id_veiculo} não encontrado.")

                motorista = session.get(Motorista, id_motorista)
                if not motorista:
                    raise ValueError(f"Motorista {id_motorista} não encontrado.")

                if km_retorno <= km_saida:
                    raise ValueError("km_retorno deve ser maior que km_saida.")

                aloc = Alocacao(
                    id_veiculo=id_veiculo,
                    id_motorista=id_motorista,
                    data_saida=datetime.now(),
                    data_retorno=datetime.now(),
                    km_saida=km_saida,
                    km_retorno=km_retorno,
                    finalidade_deslocamento=finalidade,
                )
                session.add(aloc)
                veiculo.quilometragem = km_retorno
                veiculo.status = novo_status

            print(
                f"[COMMIT OK] Alocação #{aloc.id_alocacao} registrada para {motorista.nome}; "
                f"veículo {veiculo.placa} atualizado para {veiculo.quilometragem} km ({veiculo.status})."
            )
        except (ValueError, SQLAlchemyError) as exc:
            print(f"[ROLLBACK] Transação desfeita. Motivo: {exc}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CLI de transações da frota com SQLAlchemy")
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("resumo", help="Lista veículos, KM, status e gastos com abastecimento")

    p_abast = sub.add_parser("abastecer", help="Registra abastecimento e atualiza KM do veículo")
    p_abast.add_argument("--veiculo", type=int, required=True)
    p_abast.add_argument("--motorista", type=int, required=True)
    p_abast.add_argument("--km", type=int, required=True)
    p_abast.add_argument("--litros", type=Decimal, required=True)
    p_abast.add_argument("--valor", type=Decimal, required=True)
    p_abast.add_argument(
        "--combustivel",
        choices=["Alcool", "Gasolina", "Diesel"],
        required=True,
    )
    p_abast.add_argument("--obs", type=str, default=None)
    p_abast.add_argument("--simular-erro", action="store_true")

    p_aloc = sub.add_parser("alocar", help="Registra alocação e atualiza KM e status do veículo")
    p_aloc.add_argument("--veiculo", type=int, required=True)
    p_aloc.add_argument("--motorista", type=int, required=True)
    p_aloc.add_argument("--km-saida", type=int, required=True)
    p_aloc.add_argument("--km-retorno", type=int, required=True)
    p_aloc.add_argument("--finalidade", type=str, default=None)
    p_aloc.add_argument(
        "--status",
        choices=["Em manutenção", "Disponivel", "Em uso"],
        default="Disponivel",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.comando == "resumo":
        cmd_resumo()
    elif args.comando == "abastecer":
        cmd_registrar_abastecimento(
            id_veiculo=args.veiculo,
            id_motorista=args.motorista,
            km_atual=args.km,
            litros=args.litros,
            valor_total=args.valor,
            tipo_combustivel=args.combustivel,
            observacao=args.obs,
            simular_erro=args.simular_erro,
        )
    elif args.comando == "alocar":
        cmd_registrar_alocacao(
            id_veiculo=args.veiculo,
            id_motorista=args.motorista,
            km_saida=args.km_saida,
            km_retorno=args.km_retorno,
            finalidade=args.finalidade,
            novo_status=args.status,
        )


if __name__ == "__main__":
    main()