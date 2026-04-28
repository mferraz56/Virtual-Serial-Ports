# Virtual Serial Port Lab

Este workspace agora inclui um kit Python simples para validar, no Windows, a troca de dados entre duas portas COM virtuais antes do teste em campo.

## O que foi implementado

- `serial_lab.sender`: envia payloads de texto ou bytes em hexadecimal.
- `serial_lab.receiver`: recebe frames, registra bytes em hexadecimal e o texto decodificado, e pode responder com ACK.
- `serial_lab.common`: centraliza abertura da serial, parsing de parâmetros e formatação de logs.

O objetivo do kit é separar três problemas diferentes:

1. os bytes chegaram na outra ponta;
2. o frame foi lido do jeito esperado;
3. o decode gerou o texto certo.

## Pré-requisitos

1. Criar um par de portas COM virtuais no Windows, como `COM11 <-> COM12`, usando `com0com` ou equivalente assinado.
	- Recomendado: [com0com (vovsoft fork)](https://github.com/vovsoft/com0com.git). Verifique compatibilidade com a sua versão do Windows e a necessidade de drivers assinados.
2. Ter Python 3.10+ disponível.
3. Instalar as dependências:



```powershell
python -m pip install -r requirements.txt
```

## Como rodar o receptor

Exemplo lendo linhas terminadas por `CRLF` na `COM12`:

```powershell
python -m serial_lab.receiver --port COM12 --baudrate 9600 --mode until --until "\r\n" --encoding utf-8 --errors replace --log-file logs\receiver.log
```

Exemplo lendo blocos crus de 32 bytes e encerrando após 10 segundos sem tráfego:

```powershell
python -m serial_lab.receiver --port COM12 --baudrate 9600 --mode bytes --read-size 32 --idle-exit 10
```

## Como rodar o emissor

Exemplo enviando uma mensagem simples em `COM11`:

```powershell
python -m serial_lab.sender --port COM11 --baudrate 9600 --message "TESTE 123" --suffix "\r\n"
```

Exemplo enviando payload em hexadecimal:

```powershell
python -m serial_lab.sender --port COM11 --baudrate 9600 --message "02 31 32 33 0D 0A" --hex
```

Exemplo enviando vários payloads a partir de arquivo, um por linha:

```powershell
python -m serial_lab.sender --port COM11 --baudrate 9600 --file payloads.txt --suffix "\r\n" --interval 0.5
```

## Como diagnosticar o problema de decoding

1. Rode o receptor em uma ponta da COM virtual e o emissor na outra.
2. Compare primeiro o campo `HEX=` dos logs. Se o emissor e o receptor tiverem os mesmos bytes, o transporte está correto.
3. Só depois avalie o campo `TEXT=`. Se o `HEX=` bate e o `TEXT=` está errado, o problema está no `encoding`, `errors`, terminador de linha ou parser.
4. Teste explicitamente encodings alternativos, como `utf-8`, `latin-1` ou o esperado pelo equipamento real.

## Como adaptar para os seus scripts reais

Se você já tem os scripts de produção ou mock fora deste workspace, o uso esperado é:

1. apontar o script emissor para uma ponta do par virtual;
2. apontar o receptor para a outra ponta;
3. usar este kit como referência de parâmetros e formato de log;
4. repetir o teste com o mesmo baud rate, parity, stop bits e timeout do equipamento real.

## Limitações

- A porta virtual valida a camada lógica de COM no Windows, mas não cobre ruído, temporização elétrica ou características do opto-acoplamento.
- Se o problema depender de hardware, você ainda precisará repetir pelo menos um cenário em interface serial física antes do campo.










