/** @type {import('jest').Config} */
module.exports = {
  testEnvironment: "jsdom",
  testMatch: ["<rootDir>/src/__tests__/**/*.test.ts?(x)"],
  setupFiles: ["<rootDir>/jest.setup.cjs"],
  // Babel only strips the types, so one wrong annotation never hides the rest of the tests.
  transform: {
    "^.+\\.tsx?$": [
      "babel-jest",
      {
        babelrc: false,
        configFile: false,
        presets: [
          [require.resolve("@babel/preset-env"), { targets: { node: "current" } }],
          [require.resolve("@babel/preset-react"), { runtime: "automatic" }],
          require.resolve("@babel/preset-typescript"),
        ],
      },
    ],
  },
  testTimeout: 30000,
};
