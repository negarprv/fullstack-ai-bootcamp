/** @type {import('jest').Config} */
module.exports = {
  testEnvironment: "node",
  testMatch: ["<rootDir>/src/__tests__/**/*.test.ts"],
  // Babel only strips the types, so one wrong annotation never hides the rest of the tests.
  transform: {
    "^.+\\.ts$": [
      "babel-jest",
      {
        babelrc: false,
        configFile: false,
        presets: [
          [require.resolve("@babel/preset-env"), { targets: { node: "current" } }],
          require.resolve("@babel/preset-typescript"),
        ],
      },
    ],
  },
  testTimeout: 15000,
};
