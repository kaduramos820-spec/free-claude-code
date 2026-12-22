# Rig 3D do personagem

Modelo procedural baseado na referência fornecida, com hierarquia de ossos e animações de repouso, caminhada e aceno.

## Arquivos

- `character.glb`: modelo GLB compatível com Three.js, Babylon.js, PlayCanvas, Blender e motores que suportam glTF 2.0.
- `index.html` e `character-rig.js`: visualizador web.
- `character_rig_generator.py`: gerador reproduzível do GLB (na pasta principal do pacote).
- `node_modules/three`: dependência do visualizador, incluída para facilitar a execução.

## Executar

```bash
cd character-rig
python3 -m http.server 8080
```

Abra `http://localhost:8080`. Não precisa instalar dependências: o pacote já inclui o Three.js usado pela prévia.

## Ajustar animações

As pernas, braços e tronco usam apenas ossos separados por segmentos. As animações usam principalmente rotação no eixo X para evitar torção lateral das pernas e das botas.
