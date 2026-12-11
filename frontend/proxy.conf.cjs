module.exports = {
  '/api/**': {
    target: process.env.CLAIMDESK_API_TARGET || 'http://127.0.0.1:8000',
    secure: false,
    changeOrigin: true,
    pathRewrite: { '^/api': '' },
    proxyTimeout: 0,
    timeout: 0,
  },
};
