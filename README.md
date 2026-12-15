# PPSSPP — Screen Aspect Ratio Support

**Upstream base: PPSSPP v2.0-186** (`3df406eb02f10f593c234a93031108dc2fd05dc6`). The fork keeps its display-aspect and camera changes on top of this official release.

A focused PPSSPP implementation for different display shapes: Android phones and tablets, 4:3 handhelds, ultrawide screens, and Windows handheld PCs.

The goal is simple: use the available display area without stretching the image, adding unnecessary black bars, or zooming in and cropping game content. The implementation adjusts the 3D viewing projection and the final presentation rectangle together, so a wider or taller screen can reveal more of the scene.

🇬🇧 **English** · [Português](#-português)

## Why this implementation?

PPSSPP games were designed for the PSP's 480×272 display (16:9). Modern devices have many other aspect ratios:

- 4:3 Android handhelds and tablets;
- 16:10 and other Windows handheld displays;
- ultrawide monitors and phones;
- portrait and landscape Android devices, including devices whose usable window changes shape when unfolded or rotated.

There are three common ways to handle a mismatch, and each has a drawback:

- **Stretching** changes the shape of the image.
- **Black bars** leave part of the physical display unused.
- **Zooming/cropping** fills the display by cutting off parts of the game.

This implementation takes another approach: it changes the 3D projection to expand the visible field of view where possible, then adjusts the output rectangle to match the selected display ratio. The original image is not simply stretched or enlarged and cropped.

## How it works

### 1. Aspect-ratio settings

In **Graphics → Screen aspect ratio**:

- **Disabled** keeps the regular PPSSPP presentation.
- **Automatic** reads the current output dimensions and follows the device orientation.
- **Custom** uses the configured target aspect ratio.

The setting is stored in PPSSPP's configuration and can be saved per game.

### 2. Reusing PPSSPP's VR camera/projection code

The implementation reuses the existing view and projection matrix infrastructure in `Common/VR/PPSSPPVR.cpp`. That code already contains the camera and projection transformations needed to describe a wider view.

For a normal, non-headset display, the implementation activates the relevant matrix path when the aspect-ratio or free-camera feature is enabled. It adjusts the projection scale on the appropriate axis:

- a wider target can reveal more of the scene horizontally;
- a taller or more square target can reveal more vertically.

The final presentation rectangle is adjusted in `GPU/Common/PresentationCommon.cpp` to use the same target ratio. This coordination is important: changing only the projection would not remove the unused output area.

**This does not turn an Android phone or Windows handheld into a VR headset.** It does not start OpenXR, create a headset session, or render stereoscopic eyes. It reuses PPSSPP's existing VR view/projection mathematics as an internal camera path for a regular 2D display.

### 3. Renderer integration

- **Vulkan:** enables the existing VR shader/uniform path when the display-aspect or free-camera feature is active.
- **OpenGL/GLES:** applies the equivalent adjustment before the projection matrix is uploaded by the GLES shader manager.
- **Presentation:** updates the final output rectangle so the viewport and projection agree.

The PSP HUD is kept at its normal scale; the intention is to expand the 3D view, not enlarge interface elements.

### 4. Optional free-camera controls

The port also contains **Developer Tools → Camera Tools**:

- enable/disable free-camera input;
- adjust camera sensitivity;
- drag on unused screen space to look around;
- use PPSSPP's native left analog stick for movement;
- hide the duplicate right analog while free camera is enabled.

The touch gesture is inserted after native touch controls have had the opportunity to claim a pointer. A drag that starts on a button or analog control therefore remains a control input, not a camera gesture. The default left analog position is moved only when it still matches the stock position; a user-customized layout is preserved.

## Source files involved

The build-time port script modifies these upstream PPSSPP files:

| File | Purpose |
|---|---|
| `Core/Config.h` | Adds aspect-ratio and free-camera configuration fields. |
| `Core/Config.cpp` | Registers, serializes, and labels the settings. |
| `UI/Settings/GraphicsPage.cpp` | Adds the display aspect-ratio controls to Graphics. |
| `UI/DeveloperSettingsPages.cpp` | Adds the Camera Tools developer page. |
| `Common/VR/PPSSPPVR.h` | Declares the shared projection and free-camera helpers. |
| `Common/VR/PPSSPPVR.cpp` | Implements aspect projection and free-camera yaw/pitch using existing camera matrices. |
| `GPU/Vulkan/GPU_Vulkan.cpp` | Enables the existing Vulkan VR shader path for this feature. |
| `GPU/GLES/ShaderManagerGLES.cpp`, `.h` | Applies the equivalent projection adjustment for OpenGL/GLES. |
| `GPU/Common/PresentationCommon.cpp` | Matches the final output rectangle to the selected aspect ratio. |
| `GPU/Common/ShaderUniforms.cpp` | Keeps the 2D HUD at its normal scale. |
| `UI/GamepadEmu.cpp` | Adds unused-area camera dragging and adapts the touch analog layout. |

The patch itself is maintained in [`ultrawide_camera_port.py`](ultrawide_camera_port.py). The repository workflow checks out a pinned upstream PPSSPP revision and applies this script before compiling. This is a build-time source patch; the table above lists the upstream files it changes, not additional copies stored in this fork.

## Applying the implementation

The automated workflow currently uses this upstream base revision:

`3df406eb02f10f593c234a93031108dc2fd05dc6`

To reproduce the port manually:

1. Clone the PPSSPP source at the pinned revision, including its submodules.
2. Place this repository's `ultrawide_camera_port.py` in the root of that PPSSPP source checkout.
3. Run the script with Python 3 from the PPSSPP source root:
   ```sh
   python3 ultrawide_camera_port.py
   ```
4. Build PPSSPP using the normal build instructions for the target platform.

The script deliberately checks that expected source snippets occur the expected number of times and stops if the upstream source does not match. If the upstream code changes, the patch may need to be updated; do not assume it applies cleanly to an arbitrary PPSSPP revision.

For automated builds, see [GitHub Actions](.github/workflows).

## Testing status and limitations

A successful CI build confirms that the patched source compiles for the configured targets. It does **not** prove correct behavior in every game or on every device.

The following still need systematic runtime validation:

- Vulkan and OpenGL/GLES;
- 4:3, 16:10, 16:9, and ultrawide displays;
- portrait/landscape changes, rotation changes, and display/window resizing (including foldable-device window changes);
- games with unusual camera projections, 2D scenes, FMVs, and HUD layouts;
- touch controls with default and user-customized layouts;
- Android devices with different GPU drivers and Windows handheld PCs.

The feature expands the 3D projection; it cannot guarantee that every game will expose useful additional content at every ratio. Some games use fixed camera logic, pre-rendered backgrounds, or content designed around the original PSP framing.

## Related documentation

- [Implementation details and validation checklist](docs/DisplayAspectRatioProposal.md)
- [Build/release notes](docs/ReleaseNotes-Display-Aspect-Camera-Tools.md)
- [Upstream PPSSPP project](https://github.com/hrydgard/ppsspp)

---

# 🇧🇷 Português

Uma implementação do PPSSPP para diferentes formatos de tela: celulares e tablets Android, portáteis 4:3, Windows handhelds e monitores ultrawide.

O objetivo é aproveitar a tela disponível sem deformar a imagem, deixar barras pretas desnecessárias ou aproximar a imagem a ponto de cortar partes do jogo. Para isso, a implementação ajusta a projeção 3D e a área final de apresentação em conjunto, permitindo mostrar mais da cena em telas mais largas ou mais altas.

## Por que isso é necessário?

Os jogos de PSP foram projetados para a tela 480×272 (16:9). Os dispositivos atuais usam várias proporções diferentes:

- portáteis e tablets Android 4:3;
- portáteis Windows com telas 16:10 e outros formatos;
- celulares e monitores ultrawide;
- dispositivos Android em modo retrato ou paisagem.

As soluções tradicionais têm desvantagens:

- **Esticar** deforma a imagem.
- **Barras pretas** deixam parte da tela física sem uso.
- **Zoom/corte** preenche a tela, mas remove informações das bordas da imagem.

Esta implementação usa outra abordagem: altera a projeção 3D para ampliar o campo de visão quando possível e ajusta a área final de apresentação para a mesma proporção da tela. A imagem não é simplesmente esticada, ampliada ou recortada.

## Como funciona

### 1. Configurações de proporção

Em **Graphics → Screen aspect ratio**:

- **Disabled:** mantém a apresentação normal do PPSSPP.
- **Automatic:** identifica as dimensões atuais da saída e acompanha a orientação do dispositivo.
- **Custom:** usa a proporção de tela escolhida pelo usuário.

A configuração é salva no sistema de configuração do PPSSPP e pode ser definida por jogo.

### 2. Reutilização do sistema de câmera/projeção VR do PPSSPP

A implementação reutiliza a infraestrutura existente de matrizes de visualização e projeção em `Common/VR/PPSSPPVR.cpp`. Esse código já possui as transformações de câmera e projeção necessárias para representar um campo de visão mais amplo.

Em uma tela comum, sem headset, o caminho de matrizes relevante é ativado quando a proporção de tela ou a câmera livre está habilitada. A escala da projeção é ajustada no eixo apropriado:

- uma tela mais larga pode revelar mais da cena horizontalmente;
- uma tela mais alta ou próxima de 4:3 pode revelar mais da cena verticalmente.

A área final de apresentação também é ajustada em `GPU/Common/PresentationCommon.cpp`. Isso é importante: alterar somente a projeção não removeria a área não utilizada da saída.

**Isso não transforma um celular Android ou portátil Windows em um headset VR.** A implementação não inicia OpenXR, não cria uma sessão de headset e não renderiza duas imagens estereoscópicas. Ela reutiliza a matemática de câmera/projeção VR já existente no PPSSPP como caminho interno de câmera para uma tela 2D normal.

### 3. Integração com os renderizadores

- **Vulkan:** habilita o caminho existente de shaders/uniformes VR quando a proporção de tela ou a câmera livre está ativa.
- **OpenGL/GLES:** aplica o ajuste equivalente antes do envio da matriz de projeção pelo gerenciador de shaders GLES.
- **Apresentação:** adapta a área final de saída para que a proporção do viewport e da projeção seja a mesma.

A interface 2D do PSP (HUD) mantém sua escala normal. A intenção é ampliar a visão 3D, não aumentar os elementos da interface.

### 4. Controles opcionais de câmera livre

A implementação também adiciona **Developer Tools → Camera Tools**:

- ativar/desativar a câmera livre;
- ajustar a sensibilidade;
- arrastar em uma área vazia da tela para olhar ao redor;
- movimentar-se usando o analógico esquerdo nativo do PPSSPP;
- ocultar o analógico direito duplicado enquanto a câmera livre está ativa.

O gesto de toque é inserido depois que os controles nativos têm a oportunidade de capturar o toque. Assim, um toque iniciado sobre um botão ou analógico continua sendo um comando, e não um movimento da câmera. A posição padrão do analógico esquerdo só é alterada quando ainda corresponde à posição original; layouts personalizados são preservados.

## Arquivos de código envolvidos

O script de portabilidade altera estes arquivos do código-fonte upstream do PPSSPP:

| Arquivo | Finalidade |
|---|---|
| `Core/Config.h` | Adiciona campos de configuração da proporção e da câmera livre. |
| `Core/Config.cpp` | Registra, salva e identifica as novas configurações. |
| `UI/Settings/GraphicsPage.cpp` | Adiciona os controles de proporção na página Graphics. |
| `UI/DeveloperSettingsPages.cpp` | Adiciona a página Camera Tools. |
| `Common/VR/PPSSPPVR.h` | Declara as funções compartilhadas de projeção e câmera livre. |
| `Common/VR/PPSSPPVR.cpp` | Implementa o ajuste de projeção e yaw/pitch usando as matrizes de câmera existentes. |
| `GPU/Vulkan/GPU_Vulkan.cpp` | Habilita o caminho de shaders VR existente do Vulkan para esse recurso. |
| `GPU/GLES/ShaderManagerGLES.cpp`, `.h` | Aplica o ajuste equivalente de projeção no OpenGL/GLES. |
| `GPU/Common/PresentationCommon.cpp` | Ajusta a área final de saída à proporção selecionada. |
| `GPU/Common/ShaderUniforms.cpp` | Mantém a interface 2D na escala normal. |
| `UI/GamepadEmu.cpp` | Adiciona o gesto de câmera em áreas vazias e adapta o layout do analógico. |

O patch é mantido em [`ultrawide_camera_port.py`](ultrawide_camera_port.py). O workflow automatizado baixa uma revisão específica do PPSSPP upstream e executa esse script antes da compilação. Portanto, o patch é aplicado durante o processo de build; a tabela lista os arquivos upstream modificados, não cópias adicionais desses arquivos neste fork.

## Como aplicar a implementação

O workflow automatizado usa atualmente esta revisão upstream:

`3df406eb02f10f593c234a93031108dc2fd05dc6`

Para reproduzir manualmente:

1. Clone o código-fonte do PPSSPP nessa revisão, incluindo os submódulos.
2. Coloque o arquivo `ultrawide_camera_port.py` na raiz desse checkout do PPSSPP.
3. Execute o script com Python 3, a partir da raiz do código-fonte:
   ```sh
   python3 ultrawide_camera_port.py
   ```
4. Compile o PPSSPP seguindo as instruções normais da plataforma desejada.

O script verifica se os trechos esperados do código aparecem a quantidade prevista e interrompe a execução se a versão upstream não corresponder. Se o código upstream mudar, o patch poderá precisar de atualização; não presuma que ele funciona em qualquer revisão do PPSSPP.

Para compilações automatizadas, consulte [GitHub Actions](.github/workflows).

## Estado dos testes e limitações

Uma compilação bem-sucedida no CI confirma que o código modificado compila nos alvos configurados. Isso **não** comprova o funcionamento correto em todos os jogos ou dispositivos.

Ainda é necessário testar sistematicamente:

- Vulkan e OpenGL/GLES;
- telas 4:3, 16:10, 16:9 e ultrawide;
- mudanças entre retrato/paisagem e redimensionamento da janela;
- jogos com projeções de câmera incomuns, cenas 2D, vídeos e HUDs;
- controles de toque com layout padrão e personalizado;
- dispositivos Android com diferentes GPUs/drivers e portáteis Windows.

O recurso amplia a projeção 3D, mas não garante que todo jogo mostre conteúdo adicional útil em qualquer proporção. Alguns jogos usam lógica de câmera fixa, fundos pré-renderizados ou enquadramentos feitos especificamente para a tela original do PSP.

## Documentação relacionada

- [Detalhes da implementação e lista de validação](docs/DisplayAspectRatioProposal.md)
- [Notas de build e release](docs/ReleaseNotes-Display-Aspect-Camera-Tools.md)
- [Projeto PPSSPP upstream](https://github.com/hrydgard/ppsspp)

---

This fork is an implementation proposal for different display aspect ratios. It is not an official PPSSPP release.
