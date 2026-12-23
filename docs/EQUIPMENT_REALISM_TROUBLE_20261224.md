# 설비 3D 실사화와 트러블 조작 예제 · 2026-12-24

설비 8종의 3D를 실제 공장에 놓인 기계처럼 다시 만들고, 각 설비 화면에 **트러블 예제** 23개를 넣었습니다. 설비 화면의 **트러블 예제** 단추를 누르면 증상, 원인 확인 방법, 조작 방향이 나오고, 조작을 하나씩 바꿀 때마다 3D 제품·경광등·조작반이 함께 변합니다.

## 1. 설비 3D

| 항목 | 내용 |
|---|---|
| 주변 환경 | Blender로 만든 공장(높은 천장, 벽, 선반, 사일로, 주차된 라인)을 360° 배경과 조명으로 사용합니다. 시점을 돌려도 벽과 바닥이 휘지 않도록 간단한 공장 형상에 투영합니다. |
| 재질 | 도장, 연마 강, 헤어라인 강, 주물, 고무 표면을 확대해도 보이도록 표면 무늬·기름때·먼지·모서리 벗겨짐을 입혔습니다. |
| 기계 부품 | 모터·감속기·호스·배관·밸브·압력계·제어반·안전 커버·레벨링 마운트·경고 라벨·명판·건조 호퍼·원료통을 공통 부품으로 만들어 8개 설비에 배치했습니다. |
| 조작반 | 3D 조작반 화면에 공정 조건에 입력한 온도와 운전 상태를 표시합니다. 입력하지 않은 값은 ‘미입력’으로 둡니다. |
| 화질 조절 | 그래픽 성능이 낮으면 해상도, 후처리, 그림자 순서로 낮춥니다. 배경 파일을 받지 못하면 기존의 단순한 배경으로 표시합니다. |
| 정지 이미지 | **실사 렌더 이미지**는 3D와 같은 Blender 모델을 경로 추적으로 렌더링한 것입니다. 기존 Unreal 이미지는 예전 형상이라 [output/unreal/web-stills](../output/unreal/web-stills)로 옮겨 보관했습니다. |

배경, 표면 무늬, 라벨은 모두 이 저장소의 스크립트로 만들었으며 외부 소재를 내려받지 않았습니다. 설비는 특정 제조사의 도면이 아닌 설명용 모형입니다.

## 2. 트러블 예제

| 설비 | 예제 |
|---|---|
| 사출 | 미충전, 은줄, 플래시, 싱크 마크, 휨 |
| 압출 | 다이 드룰, 외경 흔들림(서징) |
| 시트 | 롤 점착, 폭 방향 두께 편차 |
| 캐스트 필름 | 드로 레조넌스, 폭 수축(네크인), 박리 불안 |
| 블로운 필름 | 버블 흔들림, 필름 피시아이 |
| 블로우 성형 | 패리슨 처짐, 용기 벽 두께 불균일 |
| 컴파운딩 | 토크 급등, 미용융 알갱이, 벤트 역류, 스트랜드 기포 |
| 스트로 | 타원, 절단 균열, 외경 변화 |

각 예제는 **증상 → 원인 확인 → 공정 조작 → 중지·복귀 기준** 순서입니다. 조작 항목마다 개선 방향, 이유, 함께 확인할 부작용을 적었습니다. **다음 개선 조작 적용**은 한 번에 한 항목만 바꿉니다. 트러블슈팅 탭의 점검 항목에서도 **3D 설비에서 조작해 보기**로 바로 열 수 있습니다.

### 반응의 의미

이상 정도는 1(뚜렷)에서 0(안정)까지의 설명용 값입니다. 개선 방향으로 바꾸면 항목별 비중만큼 줄고, 반대로 바꾸면 커집니다. **실제 공정의 예측값이 아니며**, 설정 수치를 제시하지 않습니다. 결함의 크기와 색은 알아보기 쉽게 과장했습니다. 예제의 전제와 다른 원인이라면 조작 방향도 달라지므로 원인 확인을 먼저 합니다.

### 근거

예제는 기존 트러블슈팅 자료(`data/troubleshooting_kb.json`)의 원인·진단·중지 기준과 출처를 사용합니다. 자료에 없던 두 항목은 다음 문헌을 추가했습니다.

- 서징: Jim Frankland, “Surging”, *SPE Extrusion Division Consultants Corner* 31(2), 2004
- 드로 레조넌스: [Chambon 외 1996(초록, LLDPE)](https://www.osti.gov/biblio/602824-validation-model-cast-film-process), [Bechert 2020(초록)](https://arxiv.org/abs/2001.03363). PHA 자료가 아니므로 방향만 참고합니다.

## 3. 파일

| 파일 | 역할 |
|---|---|
| `scripts/pha_blender_kit.py`, `scripts/create_<설비>_motion.py` | 공통 부품과 설비별 모델 |
| `scripts/pha_factory_hall.py`, `scripts/create_studio_assets.py`, `scripts/create_surface_textures.py` | 공장 배경, 조명, 표면 무늬, 라벨 |
| `scripts/pack_equipment_renders.py` | 정지 이미지와 모델의 일치 여부를 기록(모델보다 오래된 이미지는 거부) |
| `machine-surfaces.js`, `machine-viewer.js` | 재질·배경·후처리, 화질 조절 |
| `equipment-trouble-data.js` | 예제 23개의 문구, 조작 방향, 시점 |
| `equipment-trouble-fx.js` | 3D 결함 표현 |
| `equipment-trouble.js` | 조작 패널, 경광등, 조작반 |

```powershell
# 표면 무늬와 라벨 → 공장 배경 → 설비(모델만 만들려면 뒤에 -- --model-only) → 이미지 기록
python scripts/create_surface_textures.py
blender --background --factory-startup --python scripts/create_studio_assets.py
blender --background --factory-startup --python scripts/create_extrusion_motion.py
python scripts/pack_equipment_renders.py
```
