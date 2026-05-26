Neo Cutter Pro v2.7

Desenvolvida por Neandro Avelino
LinkedIn: https://www.linkedin.com/in/neandro-avelino/

Mudanças desta versão:
- Removido botão "Sobre" da interface para evitar bug visual.
- Removido "Sobre / EULA" do menu do tray.
- A ferramenta não mostra EULA ao abrir normalmente.
- EULA/informações aparecem apenas no install_or_update.bat, antes da instalação/atualização.
- Instalação/atualização sobrescreve o executável anterior em:
  %LOCALAPPDATA%\NeoCutter\Neo Cutter.exe

Arquivos recomendados na mesma pasta antes do build:
- neo_cutter.py
- requirements.txt
- build_exe.bat
- install_or_update.bat
- icon.ico
- floating.png
- pngquant.exe  (opcional, mas recomendado para PNG abaixo de 100%)

Como gerar EXE:
1. Rode:
   build_exe.bat

2. Depois rode:
   install_or_update.bat

Como rodar direto sem instalar:
python neo_cutter.py

Compressão/qualidade:
- PNG 100% = sem perda, não usa pngquant.
- PNG abaixo de 100% = usa pngquant para reduzir peso com perda controlada.
- JPG 100% = qualidade máxima do JPEG, mas JPEG nunca é matematicamente sem perda.
- WEBP 100% = lossless real.

Novidades v2.3:
- Menu Configurações no ícone oculto/tray.
- Checkbox para habilitar atalho global/macro.
- Campo para cadastrar atalho, exemplo: print_screen ou ctrl+shift+x.
- Inserção de texto inline: selecione a ferramenta Texto, clique no ponto da imagem, digite ali mesmo e confirme com OK.
- Opções rápidas de texto: tamanho e negrito ao lado da digitação.


Novidades v2.4:
- Corrigido bug da tela escurecida ao clicar fora de OK/Cancelar após selecionar área.
- Highlight agora usa película bem transparente para não esconder texto.
- Hotkey respeita o estado minimizado: se o app estava no tray, ele captura e permanece oculto.
- Adicionada lupa/zoom durante ajuste da seleção.
- Adicionado preset "PNG ultra compressão".
- Botões da barra de edição menores e mais compactos.
- Botão "Sobre" disponível apenas no menu do tray.


Novidades v2.5:
- Botão QA Report no editor.
- Cada marcação vira um item do relatório.
- Janela simples para preencher Projeto, QA, título e descrição de cada apontamento.
- Gera uma pasta com report.html e imagens:
  - captura_marcada.png
  - captura_sem_numeracao.png
- O report é local/offline e abre no navegador.


Novidades v2.6:
- Lupa removida da tela de seleção para não atrapalhar movimento/ajuste.
- Lupa adicionada no editor pós-captura com botão Lupa ON/OFF.
- Slider de zoom da lupa: 2x a 5x.


