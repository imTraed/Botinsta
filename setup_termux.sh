#!/bin/bash
# ============================================
# DEVIA BOT — Setup para Termux (Android)
# ============================================
# Ejecutar: bash setup_termux.sh
# ============================================

echo "╔══════════════════════════════════════════╗"
echo "║   DEVIA BOT — Instalación en Termux     ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# 1. Actualizar paquetes
echo "[1/4] Actualizando Termux..."
pkg update -y && pkg upgrade -y

# 2. Instalar dependencias del sistema
echo "[2/4] Instalando Python y dependencias..."
pkg install python git clang libxml2 libxslt -y

# 3. Actualizar pip
echo "[3/4] Actualizando pip..."
pip install --upgrade pip

# 4. Instalar instagrapi
echo "[4/4] Instalando instagrapi..."
pip install instagrapi

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   ✅ Instalación completada              ║"
echo "║                                          ║"
echo "║   Crea credenciales.py con tu usuario ║"
echo "║   Luego ejecuta: python bot.py           ║"
echo "╚══════════════════════════════════════════╝"
