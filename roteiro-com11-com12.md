# Roteiro de Execucao para COM11 e COM12

Este roteiro assume que voce esta no Windows e quer validar localmente a comunicacao entre duas portas COM virtuais antes de testar os scripts em campo.

## Objetivo

Usar `COM11` e `COM12` como um par virtual conectado, com o receptor ouvindo em `COM12` e o emissor enviando dados em `COM11`.

## Pre-requisitos

1. O par de portas virtuais `COM11 <-> COM12` ja precisa existir no Windows.
2. Este workspace ja deve estar aberto na pasta raiz do projeto.
3. A venv local precisa existir em `.venv`.

## Estrutura do teste

- `COM11`: ponta do emissor.
- `COM12`: ponta do receptor.
- `logs\\receiver.log`: log do receptor.

## Passo 1: abrir um PowerShell na raiz do projeto

No terminal, entre na pasta do workspace:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
```

## Passo 2: instalar dependencia

Execute uma vez para garantir que `pyserial` esta disponivel:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Passo 3: iniciar o receptor em COM12

Abra um primeiro terminal PowerShell e execute:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
.\.venv\Scripts\python.exe -m serial_lab.receiver --port COM12 --baudrate 9600 --mode until --until "\r\n" --encoding utf-8 --errors replace --log-file logs\receiver.log
```

Resultado esperado:

- o processo fica em espera, sem encerrar;
- toda mensagem recebida passa a aparecer no terminal;
- o arquivo `logs\\receiver.log` comeca a ser preenchido.

## Passo 4: iniciar o emissor em COM11

Abra um segundo terminal PowerShell e execute:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
.\.venv\Scripts\python.exe -m serial_lab.sender --port COM11 --baudrate 9600 --message "TESTE 123" --suffix "\r\n"
```

Resultado esperado:

- o emissor imprime uma linha `TX`;
- o receptor imprime uma linha `RX`;
- o `HEX=` do receptor deve corresponder ao `HEX=` esperado para `TESTE 123\r\n`.

## Passo 5: validar o transporte antes do decode

No log do receptor, verifique primeiro o campo `HEX=`.

Valor esperado para `TESTE 123\r\n`:

```text
54 45 53 54 45 20 31 32 33 0D 0A
```

Se o `HEX=` estiver correto, o transporte entre `COM11` e `COM12` esta funcionando.

## Passo 6: validar o decode

No mesmo log, verifique o campo `TEXT=`.

Resultado esperado:

```text
TEXT=TESTE 123\r\n
```

Se o `HEX=` bate e o `TEXT=` nao bate, o problema esta no `encoding`, no terminador de linha, no parser ou na estrategia de leitura.

## Passo 7: repetir com payload hexadecimal

No terminal do emissor, execute:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
.\.venv\Scripts\python.exe -m serial_lab.sender --port COM11 --baudrate 9600 --message "02 31 32 33 0D 0A" --hex
```

Use esse teste quando quiser garantir que os bytes enviados sao exatamente os bytes esperados, sem ambiguidade de encoding no lado do emissor.

## Passo 8: repetir com multiplas mensagens

Crie um arquivo `payloads.txt` na raiz com uma mensagem por linha, por exemplo:

```text
TESTE 001
TESTE 002
TESTE 003
```

Depois execute no terminal do emissor:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
.\.venv\Scripts\python.exe -m serial_lab.sender --port COM11 --baudrate 9600 --file payloads.txt --suffix "\r\n" --interval 0.5
```

Esse passo serve para verificar estabilidade e repetibilidade.

## Passo 9: testar mudanca de encoding no receptor

Para investigar suspeita de decode, pare o receptor atual e suba outra instancia com encoding alternativo.

Exemplo com `latin-1`:

```powershell
Set-Location "c:\Projetos-Git\Virtual Serial Ports"
.\.venv\Scripts\python.exe -m serial_lab.receiver --port COM12 --baudrate 9600 --mode until --until "\r\n" --encoding latin-1 --errors replace --log-file logs\receiver-latin1.log
```

Compare o `HEX=` entre os logs. Se o `HEX=` for o mesmo e o `TEXT=` mudar, a diferenca esta apenas na interpretacao dos bytes.

## Passo 10: adaptar para os scripts reais

Quando quiser trocar o kit pelos seus scripts reais:

1. configure o script emissor real para abrir `COM11`;
2. configure o script receptor real para abrir `COM12`;
3. replique exatamente o mesmo `baudrate`, `parity`, `bytesize`, `stopbits` e `timeout` do equipamento real;
4. compare os logs de bytes antes de concluir que o defeito e de decoding.

## Criterio de aceite minimo

Considere a bancada validada quando estes pontos forem verdadeiros:

1. o emissor escreve em `COM11` sem erro;
2. o receptor le em `COM12` sem perda aparente;
3. o `HEX=` recebido corresponde ao payload esperado;
4. o `TEXT=` fica correto no encoding escolhido;
5. o comportamento se repete em varias mensagens consecutivas.

## Diagnostico rapido

- Sem saida no receptor: revise se `COM11` e `COM12` realmente formam um par virtual.
- `HEX=` errado: problema de transmissao, framing, delimitador ou configuracao serial.
- `HEX=` correto e `TEXT=` errado: problema de decoding ou parser.
- Porta ocupada: algum outro processo esta com a COM aberta.

## Encerramento

Para parar os processos, pressione `Ctrl+C` em cada terminal.