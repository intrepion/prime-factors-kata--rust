use prime_factors::{prime_factors, PrimeFactorsIterator};

#[test]
fn units_and_negative_values_yield_no_factors() {
    for n in [i32::MIN, -7, 0, 1] {
        assert!(prime_factors(n).is_empty(), "input {}", n);
    }
}

#[test]
fn iterator_stays_exhausted_after_returning_factors() {
    let mut factors = PrimeFactorsIterator::new(18);
    assert_eq!(factors.by_ref().collect::<Vec<_>>(), [2, 3, 3]);
    assert_eq!(factors.next(), None);
    assert_eq!(factors.next(), None);
}

#[test]
fn factors_are_prime_sorted_and_reconstruct_each_input() {
    for n in 2..=1500 {
        let factors = prime_factors(n);
        assert!(factors.windows(2).all(|pair| pair[0] <= pair[1]), "input {}", n);
        assert!(factors.iter().all(|&p| p >= 2 && (2..p).all(|k| p % k != 0)), "input {}", n);
        assert_eq!(factors.iter().product::<i32>(), n);
    }
}
