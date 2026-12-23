// Icon source of the mobile shells: assets/logo.png and assets/icon-only.png (1024 x 1024), drawn from the suite's
// icon (../assets/favicon-flight.svg) with sharp, which @capacitor/assets installs. Nothing else to install.
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const out = path.join(__dirname, 'assets');
fs.mkdirSync(out, {
  recursive: true
});
sharp(path.join(__dirname, '..', 'assets', 'favicon-flight.svg'), {
    density: 1152
  })
  .resize(1024, 1024)
  .png()
  .toFile(path.join(out, 'logo.png'))
  .then(() => fs.copyFileSync(path.join(out, 'logo.png'), path.join(out, 'icon-only.png')))
  .catch(e => {
    console.error(`make_icon: ${e.message}`);
    process.exit(1);
  });
