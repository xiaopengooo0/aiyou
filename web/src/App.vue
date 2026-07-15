<template>
  <n-config-provider :theme-overrides="themeOverrides">
    <n-message-provider>
      <n-dialog-provider>
        <router-view />
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup lang="ts">
import type { GlobalThemeOverrides } from 'naive-ui'

const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#234c5a',
    primaryColorHover: '#315f6d',
    primaryColorPressed: '#183b46',
    primaryColorSuppl: '#668b68',
    successColor: '#668b68',
    warningColor: '#d97745',
    textColorBase: '#18221c',
    textColor1: '#18221c',
    textColor2: '#465248',
    textColor3: '#768079',
    borderRadius: '12px',
    borderRadiusSmall: '10px',
    fontFamily: "'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif",
    bodyColor: '#f5f1e8',
    cardColor: '#fbfaf6',
    modalColor: '#fbfaf6',
    popoverColor: '#fbfaf6',
    tableColor: '#fbfaf6',
    inputColor: '#f8f6ef',
    actionColor: '#efebe1',
    borderColor: '#ddd8cd',
    dividerColor: '#e8e3d8',
  },
  Button: {
    borderRadiusMedium: '12px',
    borderRadiusSmall: '10px',
    colorPrimary: '#234c5a',
    colorHoverPrimary: '#315f6d',
    colorPressedPrimary: '#183b46',
    textColorPrimary: '#ffffff',
    heightMedium: '42px',
  },
  Card: {
    borderRadius: '20px',
    color: '#fbfaf6',
    borderColor: '#e3ded3',
  },
  Input: {
    borderRadius: '12px',
    color: '#f8f6ef',
    borderColor: '#ddd8cd',
    borderHover: '#668b68',
    borderFocus: '#234c5a',
  },
  Dialog: {
    borderRadius: '20px',
  },
  Message: {
    borderRadius: '14px',
  },
}
</script>

<style>
body {
  margin: 0;
}
</style>
