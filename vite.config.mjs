export default {
  build: {
    lib: {
      entry: 'sdk-entry.js',
      name: 'KotobukiSDK',
      formats: ['iife'],
      fileName: () => 'discord-sdk.js'
    },
    outDir: 'kotobuki/web/generated',
    emptyOutDir: true
  }
};
