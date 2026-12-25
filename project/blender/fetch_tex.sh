#!/bin/bash
# 从 ambientcg 拉 CC0 扫描贴图（可商用授权）。
# ambientcg 的下载接口：https://ambientcg.com/get?file=<AssetID>_<res>-JPG.zip
set -e
TEX="${TEX_DIR:-/workspace/tex}"
mkdir -p "$TEX"
fetch() {
  local id="$1" res="$2"
  local dir="$TEX/$id"
  mkdir -p "$dir"
  if ls "$dir"/*Color* >/dev/null 2>&1; then
    echo "  = $id 已有，跳过"
    return
  fi
  echo "  ↓ $id $res"
  curl -sL -o "/tmp/$id.zip" "https://ambientcg.com/get?file=${id}_${res}-JPG.zip"
  unzip -oq "/tmp/$id.zip" -d "$dir"
  rm -f "/tmp/$id.zip"
}
fetch Bricks062 2K
fetch Wood062 2K
fetch Wood095 1K
fetch WoodFloor051 2K
fetch Concrete034 1K
fetch Metal036 1K
fetch Metal049A 1K
echo "FETCH DONE -> $TEX"
