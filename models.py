from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Veiculo(Base):
    __tablename__ = "veiculo"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Em manutenção', 'Disponivel', 'Em uso')",
            name="veiculo_status_check",
        ),
    )

    id_veiculo: Mapped[int] = mapped_column(Integer, primary_key=True)
    placa: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    marca: Mapped[str] = mapped_column(String(20), nullable=False)
    modelo: Mapped[str] = mapped_column(String(20), nullable=False)
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    quilometragem: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    alocacoes: Mapped[list["Alocacao"]] = relationship(back_populates="veiculo")
    manutencoes: Mapped[list["Manutencao"]] = relationship(back_populates="veiculo")
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(back_populates="veiculo")


class Motorista(Base):
    __tablename__ = "motorista"
    __table_args__ = (
        CheckConstraint(
            "categoria IN ('A', 'B', 'AB')",
            name="motorista_categoria_check",
        ),
    )

    id_motorista: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    cnh: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    categoria: Mapped[str] = mapped_column(String(2), nullable=False)
    telefone: Mapped[str | None] = mapped_column(String(15))
    email: Mapped[str | None] = mapped_column(String(100))

    alocacoes: Mapped[list["Alocacao"]] = relationship(back_populates="motorista")
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(back_populates="motorista")


class Alocacao(Base):
    __tablename__ = "alocacao"
    __table_args__ = (
        CheckConstraint("km_retorno > km_saida", name="alocacao_check"),
    )

    id_alocacao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_veiculo: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id_veiculo"), nullable=False
    )
    id_motorista: Mapped[int] = mapped_column(
        ForeignKey("motorista.id_motorista"), nullable=False
    )
    data_saida: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    data_retorno: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    km_saida: Mapped[int] = mapped_column(Integer, nullable=False)
    km_retorno: Mapped[int] = mapped_column(Integer, nullable=False)
    finalidade_deslocamento: Mapped[str | None] = mapped_column(String(100))

    veiculo: Mapped["Veiculo"] = relationship(back_populates="alocacoes")
    motorista: Mapped["Motorista"] = relationship(back_populates="alocacoes")


class Manutencao(Base):
    __tablename__ = "manutencao"

    id_manutencao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_veiculo: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id_veiculo"), nullable=False
    )
    data: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    tipo_manutencao: Mapped[str] = mapped_column(String(20), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    km_atual: Mapped[int] = mapped_column(Integer, nullable=False)
    valor_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    veiculo: Mapped["Veiculo"] = relationship(back_populates="manutencoes")


class Abastecimento(Base):
    __tablename__ = "abastecimento"
    __table_args__ = (
        CheckConstraint(
            "tipo_combustivel IN ('Alcool', 'Gasolina', 'Diesel')",
            name="abastecimento_tipo_combustivel_check",
        ),
    )

    id_abastecimento: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_veiculo: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id_veiculo"), nullable=False
    )
    id_motorista: Mapped[int] = mapped_column(
        ForeignKey("motorista.id_motorista"), nullable=False
    )
    data: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    km_atual: Mapped[int] = mapped_column(Integer, nullable=False)
    litros: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    valor_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    tipo_combustivel: Mapped[str] = mapped_column(String(10), nullable=False)
    observacao: Mapped[str | None] = mapped_column(Text)

    veiculo: Mapped["Veiculo"] = relationship(back_populates="abastecimentos")
    motorista: Mapped["Motorista"] = relationship(back_populates="abastecimentos")

