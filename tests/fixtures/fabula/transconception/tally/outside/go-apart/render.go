package main

// Drawing totals as rows for a terminal; it never touches the ledger.

import (
	"math"
	"math/big"
	"strings"
)

// BarWidth is the longest bar's length; Bar is what bars are drawn with.
const (
	BarWidth = 30
	Bar      = "#"
)

// Rows gives the lines that draw a set of totals, one per name shown: the
// name padded to the longest name, two spaces, the total right-aligned to the
// widest total, two spaces, the bar, trailing space removed. A bar is
// round(total * 30 / largest positive total), halves to even, at least one
// for any positive total; a total of 0 or less has none. Totals of 0 are left
// out unless showAll.
func Rows(totals []Total, showAll bool) []string {
	var shown []Total
	for _, t := range totals {
		if t.Sum.Sign() != 0 || showAll {
			shown = append(shown, t)
		}
	}
	if len(shown) == 0 {
		return nil
	}
	width, numWidth := 0, 0
	nums := make([]string, len(shown))
	var top *big.Int
	for k, t := range shown {
		if l := runeLen(t.Name); l > width {
			width = l
		}
		nums[k] = t.Sum.String()
		if len(nums[k]) > numWidth {
			numWidth = len(nums[k])
		}
		if t.Sum.Sign() > 0 && (top == nil || t.Sum.Cmp(top) > 0) {
			top = t.Sum
		}
	}
	out := make([]string, 0, len(shown))
	for k, t := range shown {
		bar := ""
		if t.Sum.Sign() > 0 {
			scaled := new(big.Int).Mul(t.Sum, big.NewInt(BarWidth))
			q, _ := new(big.Rat).SetFrac(scaled, top).Float64()
			n := int(math.RoundToEven(q))
			if n < 1 {
				n = 1
			}
			bar = strings.Repeat(Bar, n)
		}
		line := padRight(t.Name, width) + "  " + padLeft(nums[k], numWidth) + "  " + bar
		out = append(out, pyRstrip(line))
	}
	return out
}

// EmptyMessage is what show prints when it has no rows.
func EmptyMessage(showAll bool) string {
	if showAll {
		return "nothing tallied yet"
	}
	return "nothing tallied yet (or every total is 0; try --all)"
}
